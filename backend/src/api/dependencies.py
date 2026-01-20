"""Dependency injection module for token management system."""

from typing import AsyncGenerator, Generator
from sqlmodel.ext.asyncio.session import AsyncSession
from fastapi import Depends, HTTPException, status
from ..core.database import get_async_session
from ..services.token_service import TokenService
from ..models.token_models import Token
from ..core.token_manager import TokenManager, TokenAwareAgentWrapper, TokenAwareOpenAIClient
import structlog


logger = structlog.get_logger(__name__)


async def get_token_service(
    session: AsyncSession = Depends(get_async_session)
) -> Generator[TokenService, None, None]:
    """
    Get a token service instance with the current session.

    Args:
        session: Async database session

    Yields:
        TokenService instance
    """
    try:
        token_service = TokenService()
        yield token_service
    except Exception as e:
        logger.error("Error creating token service", error=str(e))
        raise


async def get_token_manager(
    session: AsyncSession = Depends(get_async_session)
) -> Generator[TokenManager, None, None]:
    """
    Get a token manager instance with the current session.

    Args:
        session: Async database session

    Yields:
        TokenManager instance
    """
    try:
        token_manager = TokenManager(session=session)
        yield token_manager
    except Exception as e:
        logger.error("Error creating token manager", error=str(e))
        raise


async def get_token_aware_agent_wrapper(
    session: AsyncSession = Depends(get_async_session)
) -> Generator[TokenAwareAgentWrapper, None, None]:
    """
    Get a token-aware agent wrapper instance with the current session.

    Args:
        session: Async database session

    Yields:
        TokenAwareAgentWrapper instance
    """
    try:
        wrapper = TokenAwareAgentWrapper(session=session)
        yield wrapper
    except Exception as e:
        logger.error("Error creating token-aware agent wrapper", error=str(e))
        raise


async def get_valid_token(
    token_service: TokenService = Depends(get_token_service),
    session: AsyncSession = Depends(get_async_session)
) -> Token:
    """
    Get a valid token, refreshing if necessary.

    Args:
        token_service: Token service instance
        session: Async database session

    Returns:
        Valid Token instance
    """
    try:
        valid_token = token_service.get_valid_token(session)
        if not valid_token:
            # Try to ensure we have a valid token
            valid_token = token_service.ensure_valid_token(session)

        if not valid_token:
            logger.error("No valid token available")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="No valid token available"
            )

        logger.debug("Successfully retrieved valid token", token_id=valid_token.id)
        return valid_token
    except Exception as e:
        logger.error("Error retrieving valid token", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving valid token: {str(e)}"
        )


async def get_token_aware_openai_client(
    session: AsyncSession = Depends(get_async_session)
) -> Generator[TokenAwareOpenAIClient, None, None]:
    """
    Get a token-aware OpenAI client instance with the current session.

    Args:
        session: Async database session

    Yields:
        TokenAwareOpenAIClient instance
    """
    try:
        client = TokenAwareOpenAIClient(session=session)
        yield client
    except Exception as e:
        logger.error("Error creating token-aware OpenAI client", error=str(e))
        raise


def get_token_threshold_hours() -> int:
    """
    Get the token expiry threshold hours from configuration.

    Returns:
        Threshold hours for token expiry
    """
    from ..core.config import get_settings
    settings = get_settings()
    return settings.QWEN_TOKEN_EXPIRY_THRESHOLD_HOURS


def get_token_refresh_interval_minutes() -> int:
    """
    Get the token refresh interval from configuration.

    Returns:
        Refresh interval in minutes
    """
    from ..core.config import get_settings
    settings = get_settings()
    return settings.QWEN_TOKEN_REFRESH_INTERVAL_MINUTES


def get_max_concurrent_agents() -> int:
    """
    Get the maximum number of concurrent agents from configuration.

    Returns:
        Maximum concurrent agents
    """
    from ..core.config import get_settings
    settings = get_settings()
    return settings.QWEN_MAX_CONCURRENT_AGENTS