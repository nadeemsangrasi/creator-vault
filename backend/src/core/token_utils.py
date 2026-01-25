"""Utility functions for token management and expiry checking."""

from datetime import datetime
from typing import Optional
import time
import structlog


logger = structlog.get_logger(__name__)


def is_token_expired(expiry_date_ms: int, threshold_hours: int = 0) -> bool:
    """
    Check if token is expired or will expire within threshold hours.

    Args:
        expiry_date_ms: Expiration date in milliseconds since epoch
        threshold_hours: Hours before expiry to consider as expired

    Returns:
        True if token is expired or will expire within threshold hours
    """
    current_time_ms = int(time.time() * 1000)
    threshold_ms = threshold_hours * 60 * 60 * 1000
    is_expired = expiry_date_ms - threshold_ms <= current_time_ms

    if is_expired:
        logger.info("Token is expired during refresh check",
                   expiry_date_ms=expiry_date_ms,
                   current_time_ms=current_time_ms,
                   threshold_hours=threshold_hours)
    else:
        logger.debug("Token is not expired during refresh check",
                    expiry_date_ms=expiry_date_ms,
                    current_time_ms=current_time_ms,
                    threshold_hours=threshold_hours)

    return is_expired


def is_token_expiring_soon(expiry_date_ms: int, threshold_hours: int = 1) -> bool:
    """
    Check if token is expiring soon (within threshold hours).

    Args:
        expiry_date_ms: Expiration date in milliseconds since epoch
        threshold_hours: Hours before expiry to consider as expiring soon

    Returns:
        True if token will expire within threshold hours
    """
    current_time_ms = int(time.time() * 1000)
    threshold_ms = threshold_hours * 60 * 60 * 1000
    is_soon = 0 < expiry_date_ms - current_time_ms <= threshold_ms

    if is_soon:
        logger.info("Token is expiring soon during status check",
                   expiry_date_ms=expiry_date_ms,
                   threshold_hours=threshold_hours,
                   time_to_expiry_ms=expiry_date_ms - current_time_ms)
    else:
        logger.debug("Token is not expiring soon during status check",
                    expiry_date_ms=expiry_date_ms,
                    threshold_hours=threshold_hours,
                    time_to_expiry_ms=expiry_date_ms - current_time_ms if expiry_date_ms > current_time_ms else 0)

    return is_soon


def get_token_ttl_seconds(expiry_date_ms: int) -> int:
    """
    Get the time-to-live in seconds for a token.

    Args:
        expiry_date_ms: Expiration date in milliseconds since epoch

    Returns:
        TTL in seconds (0 or negative if expired)
    """
    current_time_ms = int(time.time() * 1000)
    ttl_ms = expiry_date_ms - current_time_ms
    ttl_seconds = ttl_ms // 1000

    logger.debug("Calculated token TTL",
                expiry_date_ms=expiry_date_ms,
                ttl_seconds=ttl_seconds)

    return ttl_seconds


def format_timestamp_to_iso(timestamp_ms: int) -> str:
    """
    Convert a timestamp in milliseconds to ISO format string.

    Args:
        timestamp_ms: Timestamp in milliseconds since epoch

    Returns:
        ISO format string
    """
    try:
        dt = datetime.fromtimestamp(timestamp_ms / 1000.0)
        iso_str = dt.isoformat()
        logger.debug("Formatted timestamp to ISO",
                    timestamp_ms=timestamp_ms,
                    iso_format=iso_str)
        return iso_str
    except Exception as e:
        logger.error("Failed to format timestamp to ISO",
                    timestamp_ms=timestamp_ms,
                    error=str(e))
        return ""


def should_refresh_token(expiry_date_ms: int,
                        threshold_hours: int = 1,
                        grace_period_minutes: int = 5) -> bool:
    """
    Determine if a token should be refreshed based on expiry time and grace period.

    Args:
        expiry_date_ms: Expiration date in milliseconds since epoch
        threshold_hours: Hours before expiry to consider for refresh
        grace_period_minutes: Additional buffer time in minutes

    Returns:
        True if token should be refreshed
    """
    # First check if it's expiring soon based on threshold
    expiring_soon = is_token_expiring_soon(expiry_date_ms, threshold_hours)

    # Add a grace period to avoid refreshing right at the threshold
    current_time_ms = int(time.time() * 1000)
    grace_period_ms = grace_period_minutes * 60 * 1000
    adjusted_threshold_ms = (threshold_hours * 60 * 60 * 1000) + grace_period_ms
    should_refresh = expiry_date_ms - current_time_ms <= adjusted_threshold_ms

    logger.debug("Token refresh decision",
                expiring_soon=expiring_soon,
                should_refresh=should_refresh,
                expiry_date_ms=expiry_date_ms,
                threshold_hours=threshold_hours,
                grace_period_minutes=grace_period_minutes)

    return should_refresh


def check_token_expiry_status(expiry_date_ms: int,
                             threshold_hours: int = 1) -> dict:
    """
    Check the status of a token's expiry and return detailed information.

    Args:
        expiry_date_ms: Expiration date in milliseconds since epoch
        threshold_hours: Hours before expiry to consider as expiring soon

    Returns:
        Dictionary with expiry status information
    """
    current_time_ms = int(time.time() * 1000)
    ttl_ms = expiry_date_ms - current_time_ms
    ttl_seconds = ttl_ms // 1000

    is_expired = is_token_expired(expiry_date_ms)
    is_expiring_soon = is_token_expiring_soon(expiry_date_ms, threshold_hours)

    status_info = {
        "is_expired": is_expired,
        "is_expiring_soon": is_expiring_soon,
        "time_to_live_seconds": ttl_seconds,
        "expiry_date_iso": format_timestamp_to_iso(expiry_date_ms),
        "current_time_iso": format_timestamp_to_iso(current_time_ms),
        "threshold_hours": threshold_hours
    }

    # Log token expiration status check with detailed information
    if is_expired:
        logger.info("Token expiration status: EXPIRED",
                   expiry_date_ms=expiry_date_ms,
                   current_time_ms=current_time_ms,
                   time_since_expiry_seconds=-ttl_seconds,
                   threshold_hours=threshold_hours)
    elif is_expiring_soon:
        logger.info("Token expiration status: EXPIRING SOON",
                   expiry_date_ms=expiry_date_ms,
                   current_time_ms=current_time_ms,
                   time_to_expiry_seconds=ttl_seconds,
                   threshold_hours=threshold_hours)
    else:
        logger.info("Token expiration status: VALID",
                   expiry_date_ms=expiry_date_ms,
                   current_time_ms=current_time_ms,
                   time_to_expiry_seconds=ttl_seconds,
                   threshold_hours=threshold_hours)

    return status_info


def needs_token_refresh(expiry_date_ms: int,
                       threshold_hours: int = 1,
                       grace_period_minutes: int = 5) -> bool:
    """
    Determine if a token needs to be refreshed based on expiry time.

    Args:
        expiry_date_ms: Expiration date in milliseconds since epoch
        threshold_hours: Hours before expiry to consider for refresh
        grace_period_minutes: Additional buffer time in minutes

    Returns:
        True if token needs refresh, False otherwise
    """
    # Check if token is already expired
    if is_token_expired(expiry_date_ms):
        logger.debug("Token needs refresh: already expired",
                     expiry_date_ms=expiry_date_ms)
        return True

    # Check if token is expiring soon based on threshold
    if is_token_expiring_soon(expiry_date_ms, threshold_hours):
        logger.debug("Token needs refresh: expiring soon",
                     expiry_date_ms=expiry_date_ms,
                     threshold_hours=threshold_hours)
        return True

    # Additional check with grace period
    current_time_ms = int(time.time() * 1000)
    threshold_ms = (threshold_hours * 60 * 60 * 1000) + (grace_period_minutes * 60 * 1000)
    needs_refresh = expiry_date_ms - current_time_ms <= threshold_ms

    logger.debug("Token refresh check completed",
                 needs_refresh=needs_refresh,
                 expiry_date_ms=expiry_date_ms,
                 threshold_hours=threshold_hours,
                 grace_period_minutes=grace_period_minutes)

    return needs_refresh


def validate_token_response(response_data: dict) -> bool:
    """
    Validate a token response from the API.

    Args:
        response_data: Dictionary containing token response data

    Returns:
        True if response contains valid token data
    """
    required_fields = ['access_token', 'refresh_token', 'expires_in']
    has_required = all(field in response_data for field in required_fields)

    if has_required:
        # Additional validation
        access_token = response_data.get('access_token')
        refresh_token = response_data.get('refresh_token')
        expires_in = response_data.get('expires_in')

        valid_values = (
            access_token and isinstance(access_token, str) and len(access_token) > 0 and
            refresh_token and isinstance(refresh_token, str) and len(refresh_token) > 0 and
            expires_in and isinstance(expires_in, (int, float)) and expires_in > 0
        )

        is_valid = has_required and valid_values

        if not is_valid:
            logger.warning("Token response validation failed",
                          missing_fields=[f for f in required_fields if f not in response_data],
                          valid_values=valid_values)
    else:
        logger.warning("Token response missing required fields",
                      required_fields=required_fields,
                      received_fields=list(response_data.keys()) if isinstance(response_data, dict) else type(response_data))
        is_valid = False

    return is_valid


def verify_token_persistence(token_exists: bool,
                           token_valid: bool,
                           db_connection_ok: bool = True) -> dict:
    """
    Verify token persistence status and return detailed information.

    Args:
        token_exists: Whether a token exists in the database
        token_valid: Whether the existing token is valid
        db_connection_ok: Whether database connection is healthy

    Returns:
        Dictionary with persistence verification results
    """
    logger.debug("Verifying token persistence",
                token_exists=token_exists,
                token_valid=token_valid,
                db_connection_ok=db_connection_ok)

    verification_result = {
        "is_persistent": token_exists,
        "is_valid": token_valid if token_exists else False,
        "db_accessible": db_connection_ok,
        "persistence_status": "unknown",
        "can_operate": False
    }

    # Determine persistence status
    if not db_connection_ok:
        verification_result["persistence_status"] = "database_unavailable"
    elif not token_exists:
        verification_result["persistence_status"] = "no_token"
    elif token_exists and token_valid:
        verification_result["persistence_status"] = "valid_persistent"
        verification_result["can_operate"] = True
    elif token_exists and not token_valid:
        verification_result["persistence_status"] = "invalid_persistent"
        # Can still operate if token can be refreshed
        verification_result["can_operate"] = True  # Assuming refresh is possible

    logger.info("Token persistence verification completed",
               persistence_status=verification_result["persistence_status"],
               can_operate=verification_result["can_operate"])

    return verification_result


def check_system_recovery_readiness(token_exists: bool,
                                 token_valid: bool,
                                 db_available: bool = True) -> bool:
    """
    Check if the system is ready to recover after restart based on token persistence.

    Args:
        token_exists: Whether a token exists in the database
        token_valid: Whether the existing token is valid
        db_available: Whether the database is available

    Returns:
        True if system is ready for recovery, False otherwise
    """
    logger.debug("Checking system recovery readiness",
                token_exists=token_exists,
                token_valid=token_valid,
                db_available=db_available)

    if not db_available:
        logger.warning("System recovery not ready: database unavailable")
        return False

    if not token_exists:
        logger.info("System recovery may require manual token initialization: no token exists")
        return False  # System can't fully recover automatically without a token

    if token_exists and token_valid:
        logger.info("System is ready for automatic recovery: valid token exists")
        return True

    if token_exists and not token_valid:
        logger.info("System is ready for automatic recovery: token exists but needs refresh")
        # Even with invalid token, we can potentially refresh it automatically
        return True

    # This shouldn't happen given the above conditions, but as a fallback:
    return False