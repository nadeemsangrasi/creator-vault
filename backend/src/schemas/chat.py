"""Pydantic schemas for chat request/response validation."""
from datetime import datetime
from uuid import UUID
from typing import Optional, Literal
from pydantic import BaseModel, Field, field_validator

from src.models.chat import ChatRole


class ChatMessageBase(BaseModel):
    """Base chat message schema with common fields."""
    content: str = Field(
        ...,
        min_length=1,
        max_length=32768,  # 32KB limit per FR-015
        description="Message content"
    )


class ChatMessageCreate(ChatMessageBase):
    """Schema for creating a new chat message."""
    role: str = Field(
        ...,
        description="Role of the message sender (user, assistant, system)"
    )


class ChatMessageResponse(ChatMessageBase):
    """Schema for chat message response."""
    id: UUID = Field(..., description="Unique message identifier")
    session_id: UUID = Field(..., description="Session ID this message belongs to")
    role: str = Field(..., description="Role of the message sender")
    token_count: Optional[int] = Field(None, ge=0, description="Token count")
    model_used: Optional[str] = Field(None, description="Model used")
    parent_message_id: Optional[UUID] = Field(None, description="Parent message ID")
    timestamp: datetime = Field(..., description="Message timestamp")

    class Config:
        from_attributes = True


class ChatSessionCreate(BaseModel):
    """Schema for creating a new chat session."""
    title: Optional[str] = Field(
        default=None,
        max_length=200,
        description="Optional session title"
    )
    description: Optional[str] = Field(
        default=None,
        max_length=500,
        description="Optional session description"
    )
    model: Optional[str] = Field(
        default=None,
        max_length=100,
        description="Optional model to use for this session"
    )

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: Optional[str]) -> Optional[str]:
        """Validate title is not empty or whitespace only."""
        if v is not None and not v.strip():
            return None  # Will use default
        return v.strip() if v else None


class ChatSessionUpdate(BaseModel):
    """Schema for updating an existing chat session."""
    title: Optional[str] = Field(
        default=None,
        max_length=200,
        description="Session title"
    )
    description: Optional[str] = Field(
        default=None,
        max_length=500,
        description="Session description"
    )
    is_active: Optional[bool] = Field(
        default=None,
        description="Whether session is active"
    )


class ChatSessionResponse(BaseModel):
    """Schema for chat session response."""
    id: UUID = Field(..., description="Unique session identifier")
    user_id: str = Field(..., description="User ID who owns this session")
    title: str = Field(..., description="Session title")
    description: Optional[str] = Field(None, description="Session description")
    model_used: Optional[str] = Field(None, description="Model used")
    is_active: bool = Field(..., description="Whether session is active")
    created_at: datetime = Field(..., description="Session creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    class Config:
        from_attributes = True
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


class ChatSessionListResponse(BaseModel):
    """Schema for paginated list of chat sessions."""
    sessions: list[ChatSessionResponse] = Field(..., description="List of sessions")
    total: int = Field(..., ge=0, description="Total number of sessions")
    limit: int = Field(..., ge=1, le=100, description="Items per page")
    offset: int = Field(..., ge=0, description="Items skipped")
    has_more: bool = Field(..., description="Whether more sessions exist")


class ChatMessageListResponse(BaseModel):
    """Schema for paginated list of chat messages."""
    messages: list[ChatMessageResponse] = Field(..., description="List of messages")
    total: int = Field(..., ge=0, description="Total number of messages")
    limit: int = Field(..., ge=1, le=100, description="Items per page")
    offset: int = Field(..., ge=0, description="Items skipped")
    has_more: bool = Field(..., description="Whether more messages exist")


class ChatStreamRequest(BaseModel):
    """Schema for streaming chat request."""
    message: str = Field(
        ...,
        min_length=1,
        max_length=32768,  # 32KB limit per FR-015
        description="User's message to send to the AI agent"
    )
    session_id: Optional[UUID] = Field(
        default=None,
        description="Optional session ID to continue existing conversation"
    )
    model: Optional[str] = Field(
        default=None,
        max_length=100,
        description="Optional model override (e.g., 'openai/gpt-4', 'anthropic/claude-3-opus')"
    )
    temperature: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=2.0,
        description="Temperature for response generation (0.0-2.0)"
    )
    stream: bool = Field(
        default=True,
        description="Whether to stream the response"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "message": "What are some content ideas for a tech blog?",
                "session_id": "550e8400-e29b-41d4-a716-446655440000",
                "model": "openai/gpt-4",
                "temperature": 0.7,
                "stream": True
            }
        }


class ChatStreamEvent(BaseModel):
    """Schema for streaming chat event."""
    event: Literal["token", "tool_call", "tool_result", "completion", "error"] = Field(
        ...,
        description="Type of event in the stream"
    )
    data: dict = Field(..., description="Event-specific data payload")

    class Config:
        json_schema_extra = {
            "examples": [
                {"event": "token", "data": {"token": "Hello"}},
                {"event": "tool_call", "data": {"tool_name": "get_ideas", "arguments": '{"limit": 5}'}},
                {"event": "completion", "data": {"finish_reason": "stop"}}
            ]
        }


class MCPToolInvocationResponse(BaseModel):
    """Schema for MCP tool invocation response."""
    id: UUID = Field(..., description="Invocation identifier")
    session_id: UUID = Field(..., description="Session ID")
    message_id: Optional[UUID] = Field(None, description="Message ID")
    tool_name: str = Field(..., description="Tool name")
    status: str = Field(..., description="Status: pending, success, failed, timeout")
    execution_start_time: datetime = Field(..., description="Start timestamp")
    execution_end_time: Optional[datetime] = Field(None, description="End timestamp")
    duration_ms: Optional[int] = Field(None, ge=0, description="Duration in milliseconds")
    error_message: Optional[str] = Field(None, description="Error message if failed")

    class Config:
        from_attributes = True
