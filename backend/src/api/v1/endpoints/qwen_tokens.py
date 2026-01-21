"""API endpoints for Qwen token management."""
from typing import Optional
from fastapi import APIRouter, HTTPException, Depends
from sqlmodel import select
import structlog
import time
import datetime

from src.core.logging import get_logger
from src.services.qwen_token_manager import get_token_manager, QwenTokenManager

logger = get_logger(__name__)
router = APIRouter(prefix="/qwen-tokens", tags=["qwen-tokens"])


@router.get("/status")
async def get_token_status():
    """Get current token status and expiry information."""
    try:
        token_manager = await get_token_manager()
        token_data = await token_manager.ensure_valid_token()

        if not token_data:
            raise HTTPException(status_code=404, detail="No valid token found")

        # Calculate time until expiry
        now_ms = int(time.time() * 1000)
        time_until_expiry = token_data["expiry_date"] - now_ms
        hours_until_expiry = max(0, time_until_expiry // (1000 * 60 * 60))

        return {
            "status": "valid",
            "expires_in_hours": hours_until_expiry,
            "expiry_date": datetime.datetime.fromtimestamp(token_data["expiry_date"] / 1000).isoformat(),
            "token_type": token_data.get("token_type", "Bearer"),
            "scope": token_data.get("scope", "")
        }
    except Exception as e:
        logger.error(f"Error getting token status: {e}")
        raise HTTPException(status_code=500, detail=f"Error getting token status: {str(e)}")


@router.post("/refresh")
async def refresh_token():
    """Manually refresh the Qwen API token."""
    try:
        token_manager = await get_token_manager()

        # Get refresh token from settings
        from src.core.config import get_settings
        settings = get_settings()
        refresh_token_val = settings.QWEN_REFRESH_TOKEN

        if not refresh_token_val:
            raise HTTPException(status_code=400, detail="QWEN_REFRESH_TOKEN not configured in settings")

        result = await token_manager.refresh_token(refresh_token_val)

        if result:
            return {
                "status": "success",
                "message": "Token refreshed successfully",
                "expires_at": datetime.datetime.fromtimestamp(result["expiry_date"] / 1000).isoformat()
            }
        else:
            raise HTTPException(status_code=500, detail="Failed to refresh token")
    except Exception as e:
        logger.error(f"Error refreshing token: {e}")
        raise HTTPException(status_code=500, detail=f"Error refreshing token: {str(e)}")


@router.get("/health")
async def token_health_check():
    """Health check for token management system."""
    try:
        token_manager = await get_token_manager()
        token_data = await token_manager.ensure_valid_token()

        if not token_data:
            return {
                "status": "degraded",
                "message": "No valid token available",
                "component": "qwen-token-manager"
            }

        # Check if token expires soon (within 1 hour)
        import time
        now_ms = int(time.time() * 1000)
        time_until_expiry = token_data["expiry_date"] - now_ms
        expires_soon = time_until_expiry <= (1000 * 60 * 60)  # 1 hour in milliseconds

        if expires_soon:
            status = "warning"
            message = "Token expires soon, refresh scheduled"
        else:
            status = "healthy"
            message = "Token is valid and healthy"

        return {
            "status": status,
            "message": message,
            "component": "qwen-token-manager",
            "expires_in_minutes": max(0, time_until_expiry // (1000 * 60))
        }
    except Exception as e:
        logger.error(f"Token health check failed: {e}")
        return {
            "status": "error",
            "message": f"Token manager error: {str(e)}",
            "component": "qwen-token-manager"
        }