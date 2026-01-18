"""Chat service for business logic and chat session management."""
from datetime import datetime, timezone
from uuid import UUID, uuid4
from typing import Optional
import json
import time

from fastapi import HTTPException, status

from src.models.chat import ChatSession, ChatMessage, MCPToolInvocation, ChatRole, MCPToolStatus
from src.repositories.chat_repository import ChatSessionRepository, ChatMessageRepository, MCPToolInvocationRepository
from src.schemas.chat import (
    ChatSessionCreate,
    ChatSessionUpdate,
    ChatSessionResponse,
    ChatSessionListResponse,
    ChatMessageResponse,
    ChatMessageListResponse,
    ChatStreamRequest,
)
from src.core.logging import get_logger

logger = get_logger(__name__)


class ChatService:
    """Business logic for chat operations."""

    def __init__(
        self,
        session_repository: ChatSessionRepository,
        message_repository: ChatMessageRepository,
        invocation_repository: MCPToolInvocationRepository,
    ):
        """Initialize service with repositories."""
        self.session_repo = session_repository
        self.message_repo = message_repository
        self.invocation_repo = invocation_repository

    # Session Management

    async def create_session(
        self,
        user_id: str,
        create_data: ChatSessionCreate,
    ) -> ChatSessionResponse:
        """
        Create new chat session for user.

        Args:
            user_id: Authenticated user ID from JWT
            create_data: Session creation data

        Returns:
            Created session response
        """
        session = ChatSession(
            id=uuid4(),
            user_id=user_id,
            title=create_data.title or "Untitled Conversation",
            description=create_data.description,
            model_used=create_data.model,
            is_active=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )

        created_session = await self.session_repo.create(session)

        logger.info("Chat session created", session_id=str(created_session.id), user_id=user_id)

        return ChatSessionResponse.model_validate(created_session)

    async def get_session(
        self,
        session_id: UUID,
        user_id: str,
    ) -> ChatSessionResponse:
        """Get session by ID with authorization check."""
        session = await self.session_repo.get_by_id_and_user(session_id, user_id)

        if not session:
            logger.warning("Session not found", session_id=str(session_id), user_id=user_id)
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session {session_id} not found"
            )

        return ChatSessionResponse.model_validate(session)

    async def list_sessions(
        self,
        user_id: str,
        limit: int = 20,
        offset: int = 0,
        is_active: Optional[bool] = None,
    ) -> ChatSessionListResponse:
        """List user's chat sessions with pagination."""
        limit = max(1, min(limit, 100))

        sessions = await self.session_repo.get_by_user(user_id, limit, offset, is_active)
        total = await self.session_repo.count_by_user(user_id, is_active)

        return ChatSessionListResponse(
            sessions=[ChatSessionResponse.model_validate(s) for s in sessions],
            total=total,
            limit=limit,
            offset=offset,
            has_more=(offset + len(sessions)) < total,
        )

    async def update_session(
        self,
        session_id: UUID,
        user_id: str,
        update_data: ChatSessionUpdate,
    ) -> ChatSessionResponse:
        """Update session with authorization check."""
        session = await self.session_repo.get_by_id_and_user(session_id, user_id)

        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session {session_id} not found"
            )

        # Update fields
        update_dict = update_data.model_dump(exclude_unset=True)
        for field, value in update_dict.items():
            setattr(session, field, value)

        session.updated_at = datetime.now(timezone.utc)

        updated_session = await self.session_repo.update(session)

        logger.info("Chat session updated", session_id=str(session_id), user_id=user_id)

        return ChatSessionResponse.model_validate(updated_session)

    async def delete_session(self, session_id: UUID, user_id: str) -> None:
        """Delete session with authorization check (cascades to messages)."""
        deleted = await self.session_repo.delete_by_id_and_user(session_id, user_id)

        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session {session_id} not found"
            )

        logger.info("Chat session deleted", session_id=str(session_id), user_id=user_id)

    # Message Management

    async def add_message(
        self,
        session_id: UUID,
        role: str,
        content: str,
        user_id: str,
        token_count: Optional[int] = None,
        model_used: Optional[str] = None,
        parent_message_id: Optional[UUID] = None,
    ) -> ChatMessageResponse:
        """Add message to session with authorization check."""
        # Verify session exists and user owns it
        session = await self.session_repo.get_by_id_and_user(session_id, user_id)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session {session_id} not found"
            )

        message = ChatMessage(
            id=uuid4(),
            session_id=session_id,
            role=role,
            content=content,
            token_count=token_count,
            model_used=model_used,
            parent_message_id=parent_message_id,
            timestamp=datetime.now(timezone.utc),
        )

        created_message = await self.message_repo.create(message)

        # Update session timestamp
        session.updated_at = datetime.now(timezone.utc)
        await self.session_repo.update(session)

        logger.debug(
            "Message added",
            message_id=str(created_message.id),
            session_id=str(session_id),
            role=role,
        )

        return ChatMessageResponse.model_validate(created_message)

    async def get_messages(
        self,
        session_id: UUID,
        user_id: str,
        limit: int = 50,
        offset: int = 0,
    ) -> ChatMessageListResponse:
        """Get messages for session with authorization check."""
        # Verify session exists and user owns it
        session = await self.session_repo.get_by_id_and_user(session_id, user_id)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session {session_id} not found"
            )

        limit = max(1, min(limit, 100))

        messages = await self.message_repo.get_by_session(session_id, limit, offset)
        total = await self.message_repo.count_by_session(session_id)

        return ChatMessageListResponse(
            messages=[ChatMessageResponse.model_validate(m) for m in messages],
            total=total,
            limit=limit,
            offset=offset,
            has_more=(offset + len(messages)) < total,
        )

    async def get_message_history_for_context(
        self,
        session_id: UUID,
        user_id: str,
        max_messages: int = 20,
    ) -> list[dict]:
        """Get recent message history formatted for AI context."""
        messages = await self.message_repo.get_latest_by_session(session_id, max_messages)

        return [
            {
                "role": msg.role,
                "content": msg.content,
            }
            for msg in messages
        ]

    # MCP Tool Invocation Tracking

    async def track_tool_invocation(
        self,
        session_id: UUID,
        tool_name: str,
        input_params: dict,
        message_id: Optional[UUID] = None,
    ) -> MCPToolInvocation:
        """Start tracking a tool invocation."""
        invocation = MCPToolInvocation(
            id=uuid4(),
            session_id=session_id,
            message_id=message_id,
            tool_name=tool_name,
            input_params=json.dumps(input_params),
            status=MCPToolStatus.PENDING.value,
            execution_start_time=datetime.now(timezone.utc),
        )

        return await self.invocation_repo.create(invocation)

    async def complete_tool_invocation(
        self,
        invocation_id: UUID,
        result: dict,
    ) -> MCPToolInvocation:
        """Mark tool invocation as completed."""
        invocation = await self.invocation_repo.get_by_id(invocation_id)
        if not invocation:
            raise ValueError(f"Invocation {invocation_id} not found")

        end_time = datetime.now(timezone.utc)
        duration_ms = int((end_time - invocation.execution_start_time).total_seconds() * 1000)

        return await self.invocation_repo.mark_completed(invocation_id, json.dumps(result), duration_ms)

    async def fail_tool_invocation(
        self,
        invocation_id: UUID,
        error_message: str,
    ) -> MCPToolInvocation:
        """Mark tool invocation as failed."""
        invocation = await self.invocation_repo.get_by_id(invocation_id)
        if not invocation:
            raise ValueError(f"Invocation {invocation_id} not found")

        end_time = datetime.now(timezone.utc)
        duration_ms = int((end_time - invocation.execution_start_time).total_seconds() * 1000)

        return await self.invocation_repo.mark_failed(invocation_id, error_message, duration_ms)

    async def get_tool_invocations(
        self,
        session_id: UUID,
        user_id: str,
        limit: int = 100,
    ) -> list[MCPToolInvocation]:
        """Get tool invocations for a session."""
        # Verify session ownership
        session = await self.session_repo.get_by_id_and_user(session_id, user_id)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session {session_id} not found"
            )

        return await self.invocation_repo.get_by_session(session_id, limit)
