"""Chat repository for database operations with user scoping."""
from datetime import timezone
from typing import Optional
from uuid import UUID
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.chat import ChatSession, ChatMessage, MCPToolInvocation
from src.repositories.base_repository import BaseRepository


class ChatSessionRepository(BaseRepository[ChatSession]):
    """Repository for chat session database operations."""

    def __init__(self, session: AsyncSession):
        """Initialize chat session repository with database session."""
        super().__init__(ChatSession, session)

    async def get_by_id_and_user(self, id: UUID, user_id: str) -> Optional[ChatSession]:
        """Get session by ID with user scoping for authorization."""
        result = await self.session.execute(
            select(ChatSession).where(ChatSession.id == id, ChatSession.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def get_by_user(
        self,
        user_id: str,
        limit: int = 20,
        offset: int = 0,
        is_active: Optional[bool] = None,
    ) -> list[ChatSession]:
        """Get sessions for user with pagination and filtering."""
        query = select(ChatSession).where(ChatSession.user_id == user_id)

        if is_active is not None:
            query = query.where(ChatSession.is_active == is_active)

        query = query.order_by(ChatSession.updated_at.desc())
        query = query.limit(limit).offset(offset)

        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def count_by_user(self, user_id: str, is_active: Optional[bool] = None) -> int:
        """Count sessions for user matching filters."""
        query = select(func.count()).select_from(ChatSession).where(ChatSession.user_id == user_id)

        if is_active is not None:
            query = query.where(ChatSession.is_active == is_active)

        result = await self.session.execute(query)
        return result.scalar() or 0

    async def delete_by_id_and_user(self, id: UUID, user_id: str) -> bool:
        """Delete session by ID with user authorization."""
        session = await self.get_by_id_and_user(id, user_id)
        if not session:
            return False

        await self.session.delete(session)
        await self.session.flush()
        return True


class ChatMessageRepository(BaseRepository[ChatMessage]):
    """Repository for chat message database operations."""

    def __init__(self, session: AsyncSession):
        """Initialize chat message repository with database session."""
        super().__init__(ChatMessage, session)

    async def get_by_session(
        self,
        session_id: UUID,
        limit: int = 50,
        offset: int = 0,
    ) -> list[ChatMessage]:
        """Get messages for a session with pagination."""
        query = select(ChatMessage).where(ChatMessage.session_id == session_id)
        query = query.order_by(ChatMessage.timestamp.asc())
        query = query.limit(limit).offset(offset)

        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def count_by_session(self, session_id: UUID) -> int:
        """Count messages in a session."""
        query = select(func.count()).select_from(ChatMessage).where(ChatMessage.session_id == session_id)
        result = await self.session.execute(query)
        return result.scalar() or 0

    async def get_latest_by_session(self, session_id: UUID, limit: int = 10) -> list[ChatMessage]:
        """Get latest messages from a session for context."""
        query = select(ChatMessage).where(ChatMessage.session_id == session_id)
        query = query.order_by(ChatMessage.timestamp.desc())
        query = query.limit(limit)

        result = await self.session.execute(query)
        return list(result.scalars().all())[::-1]  # Reverse to get chronological order


class MCPToolInvocationRepository(BaseRepository[MCPToolInvocation]):
    """Repository for MCP tool invocation tracking."""

    def __init__(self, session: AsyncSession):
        """Initialize MCP invocation repository with database session."""
        super().__init__(MCPToolInvocation, session)

    async def get_by_session(self, session_id: UUID, limit: int = 100) -> list[MCPToolInvocation]:
        """Get tool invocations for a session."""
        query = select(MCPToolInvocation).where(MCPToolInvocation.session_id == session_id)
        query = query.order_by(MCPToolInvocation.execution_start_time.desc())
        query = query.limit(limit)

        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def create_with_timing(
        self,
        invocation: MCPToolInvocation,
    ) -> MCPToolInvocation:
        """Create invocation with automatic timing."""
        import time
        invocation.execution_start_time = datetime.now(timezone.utc)
        invocation.duration_ms = None
        return await self.create(invocation)

    async def mark_completed(
        self,
        id: UUID,
        result: str,
        duration_ms: int,
    ) -> Optional[MCPToolInvocation]:
        """Mark invocation as completed with result and timing."""
        invocation = await self.get_by_id(id)
        if not invocation:
            return None

        invocation.execution_end_time = datetime.now(timezone.utc)
        invocation.result = result
        invocation.duration_ms = duration_ms
        invocation.status = "success"

        return await self.update(invocation)

    async def mark_failed(self, id: UUID, error_message: str, duration_ms: int) -> Optional[MCPToolInvocation]:
        """Mark invocation as failed with error."""
        invocation = await self.get_by_id(id)
        if not invocation:
            return None

        invocation.execution_end_time = datetime.now(timezone.utc)
        invocation.error_message = error_message[:1000] if error_message else None
        invocation.duration_ms = duration_ms
        invocation.status = "failed"

        return await self.update(invocation)


from datetime import datetime
