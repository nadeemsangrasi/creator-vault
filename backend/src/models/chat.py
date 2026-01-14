"""Chat SQLModel for chat session and message management."""
from datetime import datetime, timezone
from uuid import UUID
from typing import Optional
from enum import Enum
from sqlmodel import Field, SQLModel, Column, String, Index


class ChatRole(str, Enum):
    """Role of the message sender."""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class MCPToolStatus(str, Enum):
    """Status of MCP tool invocation."""
    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"
    TIMEOUT = "timeout"


class ChatSession(SQLModel, table=True):
    """Chat session database model for conversation tracking."""

    __tablename__ = "chat_sessions"

    # Primary Key
    id: UUID = Field(
        default=None,
        primary_key=True,
        nullable=False,
        description="Unique identifier for chat session"
    )

    # Foreign Key (external user reference from Better Auth)
    user_id: str = Field(
        index=True,
        nullable=False,
        max_length=255,
        description="User identifier from JWT token (Better Auth 'sub' claim)"
    )

    # Session Metadata
    title: str = Field(
        default="Untitled Conversation",
        max_length=200,
        nullable=False,
        description="Session title or headline"
    )

    description: Optional[str] = Field(
        default=None,
        max_length=500,
        description="Optional description of the conversation"
    )

    # Model Information
    model_used: Optional[str] = Field(
        default=None,
        max_length=100,
        description="AI model used in this session (e.g., 'gpt-4', 'claude-3-opus')"
    )

    # Status
    is_active: bool = Field(
        default=True,
        nullable=False,
        description="Whether the session is currently active"
    )

    # Audit Timestamps
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        nullable=False,
        description="Timestamp when session was created (UTC)"
    )

    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        nullable=False,
        description="Timestamp when session was last modified (UTC)"
    )

    class Config:
        """Pydantic configuration."""
        json_schema_extra = {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "user_id": "user_123abc",
                "title": "Tech Blog Ideas",
                "description": "Ideas for my tech blog content",
                "model_used": "openai/gpt-4",
                "is_active": True,
                "created_at": "2026-01-12T10:30:00Z",
                "updated_at": "2026-01-12T10:30:00Z"
            }
        }


class ChatMessage(SQLModel, table=True):
    """Chat message database model for conversation messages."""

    __tablename__ = "chat_messages"

    # Primary Key
    id: UUID = Field(
        default=None,
        primary_key=True,
        nullable=False,
        description="Unique identifier for message"
    )

    # Foreign Key to ChatSession
    session_id: UUID = Field(
        foreign_key="chat_sessions.id",
        ondelete="CASCADE",
        index=True,
        nullable=False,
        description="ID of the chat session this message belongs to"
    )

    # Message Content
    role: str = Field(
        max_length=20,
        nullable=False,
        description="Role of the message sender (user, assistant, system)"
    )

    content: str = Field(
        nullable=False,
        description="Content of the message (max 32KB per FR-015)"
    )

    # Metadata
    token_count: Optional[int] = Field(
        default=None,
        ge=0,
        description="Number of tokens in the message (if calculated)"
    )

    model_used: Optional[str] = Field(
        default=None,
        max_length=100,
        description="Model used to generate this message (for assistant messages)"
    )

    parent_message_id: Optional[UUID] = Field(
        default=None,
        foreign_key="chat_messages.id",
        ondelete="SET NULL",
        description="ID of parent message for threading"
    )

    # Audit Timestamp
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        nullable=False,
        description="Timestamp when message was created (UTC)"
    )

    # Indexes for efficient queries
    __table_args__ = (
        Index("idx_chatmessage_session_timestamp", "session_id", "timestamp"),
        Index("idx_chatmessage_role", "role"),
    )

    class Config:
        """Pydantic configuration."""
        json_schema_extra = {
            "example": {
                "id": "660e8400-e29b-41d4-a716-446655440001",
                "session_id": "550e8400-e29b-41d4-a716-446655440000",
                "role": "user",
                "content": "What are some content ideas for a tech blog?",
                "token_count": 15,
                "model_used": "openai/gpt-4",
                "timestamp": "2026-01-12T10:30:00Z"
            }
        }


class MCPToolInvocation(SQLModel, table=True):
    """MCP tool invocation tracking for monitoring and debugging."""

    __tablename__ = "mcp_tool_invocations"

    # Primary Key
    id: UUID = Field(
        default=None,
        primary_key=True,
        nullable=False,
        description="Unique identifier for tool invocation"
    )

    # Foreign Keys
    session_id: UUID = Field(
        foreign_key="chat_sessions.id",
        ondelete="CASCADE",
        index=True,
        nullable=False,
        description="ID of the chat session"
    )

    message_id: Optional[UUID] = Field(
        foreign_key="chat_messages.id",
        ondelete="SET NULL",
        default=None,
        description="ID of the assistant message containing tool call"
    )

    # Tool Information
    tool_name: str = Field(
        max_length=100,
        nullable=False,
        description="Name of the MCP tool invoked"
    )

    input_params: str = Field(
        nullable=False,
        description="JSON-encoded parameters passed to the tool"
    )

    result: Optional[str] = Field(
        default=None,
        description="JSON-encoded result returned by the tool"
    )

    # Status Tracking
    status: str = Field(
        max_length=20,
        nullable=False,
        default="pending",
        description="Status: pending, success, failed, timeout"
    )

    error_message: Optional[str] = Field(
        default=None,
        max_length=1000,
        description="Error message if status is failed"
    )

    # Timing
    execution_start_time: datetime = Field(
        nullable=False,
        description="Timestamp when tool execution started"
    )

    execution_end_time: Optional[datetime] = Field(
        default=None,
        description="Timestamp when tool execution completed"
    )

    duration_ms: Optional[int] = Field(
        default=None,
        ge=0,
        description="Duration of tool execution in milliseconds"
    )

    # Indexes
    __table_args__ = (
        Index("idx_mcp_invocation_tool_name", "tool_name"),
        Index("idx_mcp_invocation_status", "status"),
    )

    class Config:
        """Pydantic configuration."""
        json_schema_extra = {
            "example": {
                "id": "770e8400-e29b-41d4-a716-446655440002",
                "session_id": "550e8400-e29b-41d4-a716-446655440000",
                "message_id": "660e8400-e29b-41d4-a716-446655440002",
                "tool_name": "get_ideas",
                "input_params": '{"limit": 5}',
                "result": '{"ideas": [...]}',
                "status": "success",
                "execution_start_time": "2026-01-12T10:30:01Z",
                "execution_end_time": "2026-01-12T10:30:01.150Z",
                "duration_ms": 150
            }
        }
