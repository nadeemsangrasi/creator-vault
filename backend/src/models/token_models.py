"""Token model for Qwen API token management system."""

from datetime import datetime, timezone
from typing import Optional
from sqlmodel import Field, SQLModel
from sqlalchemy import DateTime
from pydantic import BaseModel
import time


class Token(SQLModel, table=True):
    """Qwen API token database model with automatic refresh management."""

    __tablename__ = "qwen_tokens"

    # Primary Key
    id: Optional[int] = Field(
        default=None,
        primary_key=True,
        description="Auto-incrementing ID for token record"
    )

    # Token Data
    access_token: str = Field(
        nullable=False,
        description="Qwen API access token string"
    )

    refresh_token: str = Field(
        nullable=False,
        description="Qwen API refresh token string for obtaining new access tokens"
    )

    token_type: str = Field(
        default="Bearer",
        max_length=20,
        description="Token type as returned by OAuth2 flow (usually 'Bearer')"
    )

    expires_in: Optional[int] = Field(
        default=None,
        description="Duration in seconds that the access token is valid"
    )

    scope: Optional[str] = Field(
        default=None,
        max_length=200,
        description="OAuth2 scope granted to the token"
    )

    resource_url: Optional[str] = Field(
        default=None,
        max_length=500,
        description="Resource server URL if specified"
    )

    expiry_date: int = Field(
        nullable=False,
        description="Unix timestamp (milliseconds) when access token expires"
    )

    # Audit Timestamps
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        nullable=False,
        description="Timestamp when token was created (UTC)"
    )

    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        nullable=False,
        description="Timestamp when token was last updated (UTC)"
    )

    class Config:
        """Pydantic configuration."""
        json_schema_extra = {
            "example": {
                "id": 1,
                "access_token": "ey...long_token_string...",
                "refresh_token": "ref...refresh_token_string...",
                "token_type": "Bearer",
                "expires_in": 21600,
                "scope": "read write",
                "resource_url": "https://api.qwen.ai",
                "expiry_date": 1712345678000,
                "created_at": "2026-01-05T10:30:00Z",
                "updated_at": "2026-01-05T10:30:00Z"
            }
        }


class TokenCreate(SQLModel):
    """Schema for creating a new token record."""

    access_token: str
    refresh_token: str
    token_type: str = "Bearer"
    expires_in: Optional[int] = None
    scope: Optional[str] = None
    resource_url: Optional[str] = None
    expiry_date: int  # Unix timestamp in milliseconds


class TokenUpdate(SQLModel):
    """Schema for updating token information."""

    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    token_type: Optional[str] = None
    expires_in: Optional[int] = None
    scope: Optional[str] = None
    resource_url: Optional[str] = None
    expiry_date: Optional[int] = None  # Unix timestamp in milliseconds


class TokenRead(SQLModel):
    """Schema for reading token information (without sensitive data)."""

    id: int
    token_type: str
    expires_in: Optional[int]
    scope: Optional[str]
    resource_url: Optional[str]
    expiry_date: int  # Unix timestamp in milliseconds
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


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
    return expiry_date_ms - threshold_ms <= current_time_ms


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
    return 0 < expiry_date_ms - current_time_ms <= threshold_ms


def create_db_and_tables(db_url: str):
    """
    Create database tables if they don't exist.

    Args:
        db_url: Database URL for the token storage
    """
    from sqlmodel import create_engine
    engine = create_engine(db_url, echo=False)
    SQLModel.metadata.create_all(engine)