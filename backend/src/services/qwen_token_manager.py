"""Qwen API Token Management System with automatic refresh and agent integration."""
import asyncio
import sqlite3
import time
import requests
import os
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from pathlib import Path
import structlog
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from contextlib import asynccontextmanager
from sqlmodel import SQLModel, Field, create_engine, Session, select
from sqlalchemy.exc import IntegrityError
import threading
from concurrent.futures import ThreadPoolExecutor
import random
from src.core.config import get_settings
from src.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

# Define the token model using SQLModel to be compatible with the existing backend
class QwenToken(SQLModel, table=True):
    """SQLModel for storing Qwen API tokens with proper schema definition."""
    __tablename__ = "qwen_tokens"

    id: Optional[int] = Field(default=None, primary_key=True)
    access_token: str = Field(sa_column_kwargs={"nullable": False})
    refresh_token: str = Field(sa_column_kwargs={"nullable": False})  # Store encrypted in production
    token_type: str = Field(default="Bearer")
    expires_in: Optional[int] = None  # Duration in seconds that token is valid
    scope: Optional[str] = None
    resource_url: Optional[str] = None
    expiry_date: int = Field(sa_column_kwargs={"nullable": False})  # Unix timestamp (milliseconds)
    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default_factory=datetime.utcnow, sa_column_kwargs={"onupdate": datetime.utcnow})

    class Config:
        arbitrary_types_allowed = True


class QwenTokenManager:
    """Manages Qwen API tokens with automatic refresh and agent integration."""

    def __init__(self, db_path: Optional[str] = None):
        """Initialize the token manager with database connection and scheduler."""
        # Use either provided path or default to backend directory
        self.db_path = db_path or f"{Path(settings.DATABASE_URL.replace('postgresql+asyncpg://', 'sqlite:///')).parent}/qwen_tokens.db"
        self.db_lock = threading.Lock()
        self.scheduler = AsyncIOScheduler()
        self.executor = ThreadPoolExecutor(max_workers=2)

        # Initialize database
        self._init_db()

        # Token refresh configuration using settings
        self.client_id = settings.QWEN_CLIENT_ID
        self.token_url = settings.QWEN_TOKEN_URL
        self.check_interval_min = settings.QWEN_CHECK_INTERVAL_MIN  # Scheduler interval
        self.refresh_threshold_ms = settings.QWEN_REFRESH_THRESHOLD_MS  # Refresh if <= 1 hour left

        # Track the current token in memory for quick access
        self._current_token: Optional[Dict[str, Any]] = None
        self._last_token_fetch_time: float = 0

    def _init_db(self):
        """Initialize SQLite database with proper schema."""
        # Create directory if it doesn't exist
        db_dir = Path(self.db_path).parent
        db_dir.mkdir(parents=True, exist_ok=True)

        # Create engine and tables
        engine = create_engine(f"sqlite:///{self.db_path}")
        SQLModel.metadata.create_all(engine)

        logger.info(f"Qwen token database initialized at {self.db_path}")

    def _save_token_to_db(self, token_data: Dict[str, Any]) -> bool:
        """Save token data to SQLite database."""
        try:
            engine = create_engine(f"sqlite:///{self.db_path}")

            # Calculate expiry date as absolute timestamp
            now_ms = int(time.time() * 1000)
            expires_in = token_data.get("expires_in", 21600)  # Default 6 hours
            expiry_date = now_ms + (expires_in * 1000)

            token_record = QwenToken(
                access_token=token_data["access_token"],
                refresh_token=token_data["refresh_token"],
                token_type=token_data.get("token_type", "Bearer"),
                expires_in=expires_in,
                scope=token_data.get("scope", ""),
                resource_url=token_data.get("resource_url", ""),
                expiry_date=expiry_date
            )

            with Session(engine) as session:
                # Delete existing tokens (keep only the latest one)
                existing_tokens = session.exec(select(QwenToken)).all()
                for token in existing_tokens:
                    session.delete(token)

                session.add(token_record)
                session.commit()

            # Update in-memory cache
            self._current_token = {
                **token_data,
                "expiry_date": expiry_date
            }
            self._last_token_fetch_time = time.time()

            logger.info(f"Token saved to database. Expires at {datetime.fromtimestamp(expiry_date / 1000)}")
            return True

        except Exception as e:
            logger.error(f"Failed to save token to database: {e}")
            return False

    def _load_token_from_db(self) -> Optional[Dict[str, Any]]:
        """Load latest token from SQLite database."""
        try:
            engine = create_engine(f"sqlite:///{self.db_path}")

            with Session(engine) as session:
                statement = select(QwenToken).order_by(QwenToken.id.desc()).limit(1)
                token_record = session.exec(statement).first()

                if token_record:
                    return {
                        "access_token": token_record.access_token,
                        "refresh_token": token_record.refresh_token,
                        "token_type": token_record.token_type,
                        "expires_in": token_record.expires_in,
                        "scope": token_record.scope,
                        "resource_url": token_record.resource_url,
                        "expiry_date": token_record.expiry_date
                    }

        except Exception as e:
            logger.error(f"Failed to load token from database: {e}")

        return None

    def _is_expiring_soon(self, token_data: Dict[str, Any]) -> bool:
        """Check if token is expiring soon based on threshold."""
        now_ms = int(time.time() * 1000)
        return (token_data["expiry_date"] - now_ms) <= self.refresh_threshold_ms

    def _refresh_token_sync(self, refresh_token: str) -> Optional[Dict[str, Any]]:
        PROXY_LIST = [
            "http://ofmapnee:5rxsivmoxxl7@142.111.48.253:7030",
            "http://ofmapnee:5rxsivmoxxl7@23.95.150.145:6114",
            "http://ofmapnee:5rxsivmoxxl7@198.23.239.134:6540",
            "http://ofmapnee:5rxsivmoxxl7@107.172.163.27:6543",
            "http://ofmapnee:5rxsivmoxxl7@198.105.121.200:6462",
            "http://ofmapnee:5rxsivmoxxl7@64.137.96.74:6641",
            "http://ofmapnee:5rxsivmoxxl7@84.247.60.125:6095",
            "http://ofmapnee:5rxsivmoxxl7@216.10.27.159:6837",
            "http://ofmapnee:5rxsivmoxxl7@23.26.71.145:5628",
            "http://ofmapnee:5rxsivmoxxl7@23.27.208.120:5830",
        ]
        """Synchronous token refresh operation."""
        if not refresh_token:
            logger.error("No refresh token provided for refresh operation")
            return None

        payload = {
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
            "client_id": self.client_id,
        }
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 " 
            "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "en-US,en;q=0.9"
        }
        
        proxy_url = random.choice(PROXY_LIST)

        proxies = {
            "http": proxy_url,
            "https": proxy_url,  # most free proxies work for both

        }

        try:
            resp = requests.post(self.token_url, data=payload, headers=headers, proxies=proxies, timeout=15)
            resp.raise_for_status()
        except requests.RequestException as e:
            logger.error(f"Token refresh failed: {e}")
            return None

        data = resp.json()
        
        # Calculate absolute expiry date
        now_ms = int(time.time() * 1000)
        expires_in = data.get("expires_in", 21600)  # Default to 6 hours if not provided
        data["expiry_date"] = now_ms + (expires_in * 1000)

        # Save to database
        if self._save_token_to_db(data):
            logger.info(f"Token refreshed successfully. Expires at {datetime.fromtimestamp(data['expiry_date'] / 1000)}")
            return data
        else:
            logger.error("Failed to save refreshed token to database")
            return None

    async def refresh_token(self, refresh_token: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Asynchronously refresh the token using thread pool executor."""
        # Use provided refresh token, or load from database, or get from settings as fallback
        if not refresh_token:
            # First try to get the refresh token from the database (latest stored token)
            token_data = self._load_token_from_db()
            if token_data:
                refresh_token = token_data["refresh_token"]
            else:
                # If no token in database, use the one from settings
                refresh_token = settings.QWEN_REFRESH_TOKEN

        if not refresh_token:
            logger.error("No refresh token available for refresh operation")
            return None

        # Run synchronous refresh in thread pool
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            self.executor,
            self._refresh_token_sync,
            refresh_token
        )

    async def ensure_valid_token(self) -> Optional[Dict[str, Any]]:
        """Ensure we have a valid token, refreshing if necessary."""
        # First check in-memory cache if it's fresh (within 5 seconds)
        if self._current_token and (time.time() - self._last_token_fetch_time) < 5:
            if not self._is_expiring_soon(self._current_token):
                return self._current_token

        # Load from database
        token_data = self._load_token_from_db()

        if not token_data:
            logger.info("No token found in database. Attempting to refresh...")
            # Pass None to let refresh_token method handle getting the refresh token from settings
            return await self.refresh_token(None)

        if self._is_expiring_soon(token_data):
            logger.info("Token expiring soon. Refreshing...")
            # Don't pass any refresh token, let the refresh_token method get it from the database
            return await self.refresh_token()
        else:
            logger.info(f"Token still valid. Expires at {datetime.fromtimestamp(token_data['expiry_date'] / 1000)}")
            return token_data

    def _schedule_refresh_task(self):
        """Schedule the token refresh task."""
        # Since APscheduler runs in threads, we need to handle async tasks properly
        import asyncio
        from concurrent.futures import ThreadPoolExecutor

        # Store the refresh function to be called by scheduler
        def run_scheduled_refresh():
            """Wrapper to run the async refresh in a new event loop."""
            def async_refresh():
                loop = asyncio.new_event_loop()
                try:
                    # Set the event loop for this thread
                    asyncio.set_event_loop(loop)
                    # Run the async function
                    loop.run_until_complete(self._scheduled_refresh())
                finally:
                    loop.close()

            # Run in a thread to avoid blocking the scheduler
            with ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(async_refresh)
                # Wait for completion
                future.result()

        # Schedule the refresh job
        self.scheduler.add_job(
            func=run_scheduled_refresh,
            trigger=IntervalTrigger(minutes=self.check_interval_min),
            id='qwen_token_refresh',
            name='Qwen Token Auto-Refresh',
            replace_existing=True
        )

    async def _scheduled_refresh(self):
        """Scheduled refresh task to run periodically."""
        logger.info("Running scheduled token refresh check...")
        await self.ensure_valid_token()

    async def start_scheduler(self):
        """Start the token refresh scheduler."""
        if not self.scheduler.running:
            self._schedule_refresh_task()
            self.scheduler.start()
            logger.info(f"Qwen token scheduler started. Checking every {self.check_interval_min} minutes.")

    async def stop_scheduler(self):
        """Stop the token refresh scheduler."""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("Qwen token scheduler stopped.")

    async def get_valid_token(self) -> Optional[str]:
        """Get a valid access token for API calls."""
        token_data = await self.ensure_valid_token()
        if token_data:
            return token_data["access_token"]
        return None

    async def initialize_token(self):
        """Initialize the token manager by ensuring we have a valid token."""
        logger.info("Initializing Qwen token manager...")

        # Try to load existing token from DB
        token_data = self._load_token_from_db()
        print('token',token_data)

        if not token_data:
            # No token in DB, try to refresh from scratch
            refresh_token = settings.QWEN_REFRESH_TOKEN
            if refresh_token:
                await self.refresh_token(refresh_token)
            else:
                logger.warning("No refresh token found in settings. Token manager will need refresh token to acquire initial token.")
        else:
            # Check if existing token is still valid
            if self._is_expiring_soon(token_data):
                logger.info("Existing token is expiring soon. Refreshing...")
                await self.refresh_token()
            else:
                logger.info("Existing token is still valid. No refresh needed.")
                self._current_token = token_data
                self._last_token_fetch_time = time.time()


# Global token manager instance
_token_manager: Optional[QwenTokenManager] = None


async def get_token_manager() -> QwenTokenManager:
    """Get the global token manager instance, creating it if necessary."""
    global _token_manager

    if _token_manager is None:
        _token_manager = QwenTokenManager()
        await _token_manager.initialize_token()
        await _token_manager.start_scheduler()

    return _token_manager


async def shutdown_token_manager():
    """Shutdown the token manager and stop scheduler."""
    global _token_manager

    if _token_manager:
        _token_manager.stop_scheduler()
        _token_manager.executor.shutdown(wait=True)
        _token_manager = None


def get_global_token_manager_instance():
    """Get the global token manager instance without async initialization."""
    global _token_manager
    return _token_manager


async def restart_token_manager():
    """Restart the token manager with fresh scheduler."""
    global _token_manager

    # Shutdown existing manager
    if _token_manager:
        _token_manager.stop_scheduler()
        _token_manager.executor.shutdown(wait=True)

    # Create new instance
    _token_manager = QwenTokenManager()
    await _token_manager.initialize_token()
    _token_manager.start_scheduler()

    return _token_manager