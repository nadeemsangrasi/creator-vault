"""Application configuration using Pydantic Settings."""
import os
from functools import lru_cache
from typing import Optional
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with environment variable support."""

    # Database Configuration
    DATABASE_URL: str = Field(
        ...,
        description="PostgreSQL connection URL (async psycopg)"
    )

    # Better Auth Configuration
    BETTER_AUTH_SECRET: str = Field(
        ...,
        description="Better Auth secret for JWT verification (HS256)"
    )

    # CORS Configuration
    ALLOWED_ORIGINS: str = Field(
        default="http://localhost:3000",
        description="Comma-separated list of allowed CORS origins"
    )

    # Logging Configuration
    LOG_LEVEL: str = Field(
        default="INFO",
        description="Logging level (DEBUG, INFO, WARNING, ERROR)"
    )

    # Server Configuration
    HOST: str = Field(
        default="0.0.0.0",
        description="Server host"
    )
    PORT: int = Field(
        default=8000,
        description="Server port"
    )

    # Chat Configuration
    CHAT_MAX_TOKENS: int = Field(
        default=4000,
        description="Maximum tokens for chat responses"
    )
    CHAT_TEMPERATURE: float = Field(
        default=0.7,
        ge=0.0,
        le=2.0,
        description="Temperature for response generation"
    )

    # OpenAI Configuration
    OPENAI_API_KEY: str = Field(
        default="",
        description="OpenAI API key"
    )
    OPENAI_DEFAULT_MODEL: str = Field(
        default="gpt-4o",
        description="Default model for chat"
    )
    OPENAI_API_TIMEOUT: int = Field(
        default=120,
        description="OpenAI API timeout in seconds"
    )

    # OpenRouter Configuration (for flexible model selection)
    OPENROUTER_API_KEY: str = Field(
        default="",
        description="OpenRouter API key for flexible model selection"
    )
    OPENROUTER_BASE_URL: str = Field(
        default="https://openrouter.ai/api/v1",
        description="OpenRouter base URL"
    )

    # MCP Server Configuration
    MCP_SERVER_HOST: str = Field(
        default="0.0.0.0",
        description="MCP server host"
    )
    MCP_SERVER_PORT: int = Field(
        default=8001,
        description="MCP server port"
    )
    MCP_TOOL_TIMEOUT: int = Field(
        default=30,
        description="MCP tool invocation timeout in seconds"
    )

    # Rate Limiting Configuration
    RATE_LIMIT_REQUESTS_PER_MINUTE: int = Field(
        default=10,
        description="Rate limit: requests per minute per user"
    )
    RATE_LIMIT_WINDOW_SECONDS: int = Field(
        default=60,
        description="Rate limit window in seconds"
    )

    # Content Size Limits
    MAX_MESSAGE_CONTENT_SIZE: int = Field(
        default=32768,
        description="Maximum message content size in bytes (32KB)"
    )

    # Token Management Configuration
    QWEN_TOKEN_DATABASE_URL: str = Field(
        default=f"sqlite:///{os.getcwd()}/qwen_tokens.db",
        description="SQLite database URL for token storage"
    )
    QWEN_TOKEN_REFRESH_INTERVAL_MINUTES: int = Field(
        default=30,
        description="Interval in minutes for token refresh checks"
    )
    QWEN_TOKEN_EXPIRY_THRESHOLD_HOURS: int = Field(
        default=1,
        description="Refresh token if it expires within this many hours"
    )
    QWEN_TOKEN_REFRESH_TIMEOUT_SECONDS: int = Field(
        default=5,
        description="Maximum time to wait for token refresh in seconds"
    )
    QWEN_CLIENT_ID: Optional[str] = Field(
        default=None,
        description="Qwen API Client ID"
    )
    QWEN_TOKEN_URL: str = Field(
        default="https://chat.qwen.ai/api/v1/oauth2/token",
        description="Qwen token refresh endpoint URL"
    )
    QWEN_API_BASE_URL: str = Field(
        default="https://portal.qwen.ai/v1",
        description="Qwen API base URL"
    )
    QWEN_MAX_CONCURRENT_AGENTS: int = Field(
        default=100,
        description="Maximum number of concurrent agent invocations"
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )

    @field_validator("ALLOWED_ORIGINS")
    @classmethod
    def parse_cors_origins(cls, v: str) -> list[str]:
        """Parse comma-separated CORS origins into list."""
        return [origin.strip() for origin in v.split(",")]

    @field_validator("LOG_LEVEL")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate log level is one of the allowed values."""
        allowed_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        v_upper = v.upper()
        if v_upper not in allowed_levels:
            raise ValueError(f"LOG_LEVEL must be one of {allowed_levels}")
        return v_upper


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
