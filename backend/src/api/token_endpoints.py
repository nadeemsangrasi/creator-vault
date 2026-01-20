"""API endpoints for token management and monitoring."""

from typing import Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel.ext.asyncio.session import AsyncSession
from datetime import datetime
import time
import structlog

from ..models.token_models import Token, TokenRead
from ..services.token_service import TokenService
from ..core.token_utils import check_token_expiry_status, format_timestamp_to_iso
from ..api.dependencies import get_token_service, get_valid_token, get_token_threshold_hours
from ..core.config import get_settings


logger = structlog.get_logger(__name__)
router = APIRouter(prefix="/api/v1/token", tags=["token"])


@router.get("/health", response_model=Dict[str, Any])
async def get_token_health(
    token_service: TokenService = Depends(get_token_service),
    session: AsyncSession = Depends(lambda: None)  # We'll handle session manually
) -> Dict[str, Any]:
    """
    Check the status of the current token.

    Returns token status information without exposing sensitive token data.
    Implements FR-014 and FR-015: Health check endpoint that is publicly accessible
    and returns only minimal token status (valid/expired) without exposing sensitive info.
    """
    from sqlmodel import Session
    from ..core.config import get_settings

    settings = get_settings()

    # Create a sync session for token operations
    from ..core.database import engine
    with Session(engine) as sync_session:
        try:
            logger.info("Processing token health check request")

            # Get the latest token from the database
            latest_token = token_service.get_latest_token(sync_session)

            if not latest_token:
                logger.warning("No token found in database during health check")

                health_status = {
                    "status": "missing",
                    "expires_at": None,
                    "last_refresh_attempt": format_timestamp_to_iso(int(time.time() * 1000)),
                    "is_refresh_needed": True,
                    "refresh_threshold_hours": settings.QWEN_TOKEN_EXPIRY_THRESHOLD_HOURS,
                    "message": "No token exists in the system"
                }

                logger.info("Token health check completed", health_status=health_status["status"])
                return health_status

            # Check token expiry status
            expiry_status = check_token_expiry_status(
                latest_token.expiry_date,
                threshold_hours=settings.QWEN_TOKEN_EXPIRY_THRESHOLD_HOURS
            )

            # Determine overall status
            if expiry_status["is_expired"]:
                status_value = "expired"
            elif expiry_status["is_expiring_soon"]:
                status_value = "expiring_soon"
            else:
                status_value = "valid"

            health_status = {
                "status": status_value,
                "expires_at": expiry_status["expiry_date_iso"],
                "last_refresh_attempt": format_timestamp_to_iso(int(time.time() * 1000)),
                "is_refresh_needed": expiry_status["is_expiring_soon"] or expiry_status["is_expired"],
                "refresh_threshold_hours": settings.QWEN_TOKEN_EXPIRY_THRESHOLD_HOURS,
                "time_to_live_seconds": expiry_status["time_to_live_seconds"],
                "message": f"Token is {status_value}"
            }

            logger.info("Token health check completed",
                       health_status=health_status["status"],
                       token_id=latest_token.id,
                       expires_at=health_status["expires_at"])

            return health_status

        except Exception as e:
            logger.error("Error during token health check", error=str(e))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Internal server error during token health check"
            )


@router.post("/refresh", response_model=Dict[str, Any])
async def manual_token_refresh(
    force_refresh: bool = True,
    token_service: TokenService = Depends(get_token_service),
    session: AsyncSession = Depends(lambda: None)  # We'll handle session manually
) -> Dict[str, Any]:
    """
    Manually trigger a token refresh.

    Args:
        force_refresh: Whether to force a refresh regardless of token validity

    Returns:
        Status of the refresh operation
    """
    from sqlmodel import Session
    from ..core.config import get_settings

    settings = get_settings()

    # Create a sync session for token operations
    from ..core.database import engine
    with Session(engine) as sync_session:
        try:
            logger.info("Processing manual token refresh request", force_refresh=force_refresh)

            # Get the latest token
            latest_token = token_service.get_latest_token(sync_session)

            if not latest_token:
                logger.error("No token available for manual refresh")
                return {
                    "success": False,
                    "message": "No token available for refresh",
                    "new_expiry": None,
                    "previous_expiry": None
                }

            # Perform the refresh
            refreshed_token = token_service.refresh_token_from_api(
                sync_session,
                latest_token.refresh_token
            )

            if refreshed_token:
                logger.info("Manual token refresh successful",
                           old_token_id=latest_token.id,
                           new_token_id=refreshed_token.id,
                           new_expiry_date=refreshed_token.expiry_date)

                result = {
                    "success": True,
                    "message": "Token refreshed successfully",
                    "new_expiry": format_timestamp_to_iso(refreshed_token.expiry_date),
                    "previous_expiry": format_timestamp_to_iso(latest_token.expiry_date)
                }
            else:
                logger.error("Manual token refresh failed",
                            token_id=latest_token.id)

                result = {
                    "success": False,
                    "message": "Token refresh failed",
                    "new_expiry": None,
                    "previous_expiry": format_timestamp_to_iso(latest_token.expiry_date)
                }

            return result

        except Exception as e:
            logger.error("Error during manual token refresh", error=str(e))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Internal server error during token refresh"
            )


@router.get("/status", response_model=Dict[str, Any])
async def get_detailed_token_status(
    token_service: TokenService = Depends(get_token_service),
    session: AsyncSession = Depends(lambda: None)  # We'll handle session manually
) -> Dict[str, Any]:
    """
    Get detailed token status for administrative purposes.

    Returns comprehensive information about token status and refresh history.
    """
    from sqlmodel import Session
    from ..core.config import get_settings

    settings = get_settings()

    # Create a sync session for token operations
    from ..core.database import engine
    with Session(engine) as sync_session:
        try:
            logger.info("Processing detailed token status request")

            # Get the latest token
            latest_token = token_service.get_latest_token(sync_session)

            if not latest_token:
                logger.info("No token found for detailed status")

                status_info = {
                    "has_valid_token": False,
                    "access_token_expires_at": None,
                    "access_token_ttl_seconds": None,
                    "last_refresh_attempt": format_timestamp_to_iso(int(time.time() * 1000)),
                    "last_successful_refresh": None,
                    "total_refresh_attempts": 0,
                    "failed_refresh_attempts": 0,
                    "next_scheduled_refresh": None,
                    "message": "No token exists in the system"
                }

                return status_info

            # Check token expiry status
            expiry_status = check_token_expiry_status(
                latest_token.expiry_date,
                threshold_hours=settings.QWEN_TOKEN_EXPIRY_THRESHOLD_HOURS
            )

            status_info = {
                "has_valid_token": not (expiry_status["is_expired"] or expiry_status["is_expiring_soon"]),
                "access_token_expires_at": expiry_status["expiry_date_iso"],
                "access_token_ttl_seconds": expiry_status["time_to_live_seconds"],
                "last_refresh_attempt": format_timestamp_to_iso(int(time.time() * 1000)),
                "last_successful_refresh": format_timestamp_to_iso(latest_token.created_at.timestamp() * 1000) if latest_token.created_at else None,
                "total_refresh_attempts": 1,  # Simplified - in a real system this would track actual attempts
                "failed_refresh_attempts": 0,  # Simplified - in a real system this would track failures
                "next_scheduled_refresh": format_timestamp_to_iso(
                    latest_token.expiry_date - (settings.QWEN_TOKEN_EXPIRY_THRESHOLD_HOURS * 60 * 60 * 1000)
                ),
                "token_id": latest_token.id,
                "token_type": latest_token.token_type,
                "expires_in": latest_token.expires_in,
                "message": f"Token is {'valid' if not (expiry_status['is_expired'] or expiry_status['is_expiring_soon']) else 'invalid'}"
            }

            logger.info("Detailed token status retrieved",
                       token_id=latest_token.id,
                       status_info=status_info["has_valid_token"])

            return status_info

        except Exception as e:
            logger.error("Error during detailed token status check", error=str(e))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Internal server error during token status check"
            )


# Add the router to be imported elsewhere
__all__ = ["router"]