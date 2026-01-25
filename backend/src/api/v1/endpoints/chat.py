"""Streaming chat endpoint with Server-Sent Events for real-time responses."""
import json
from uuid import UUID
from typing import AsyncGenerator
from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.deps import get_current_user
from src.core.database import get_session
from src.core.config import get_settings
from src.core.logging import get_logger
from src.models.chat import ChatRole
from src.repositories.chat_repository import ChatSessionRepository, ChatMessageRepository, MCPToolInvocationRepository
from src.services.chat_service import ChatService
from src.schemas.chat import ChatStreamRequest, ChatSessionCreate, ChatSessionUpdate

logger = get_logger(__name__)
settings = get_settings()

router = APIRouter()


def get_chat_service(db: AsyncSession) -> ChatService:
    """Dependency to get chat service with repositories."""
    session_repo = ChatSessionRepository(db)
    message_repo = ChatMessageRepository(db)
    invocation_repo = MCPToolInvocationRepository(db)
    return ChatService(session_repo, message_repo, invocation_repo)


async def event_generator(
    user_id: str,
    request: ChatStreamRequest,
    chat_service: ChatService,
    auth_headers: dict = {},
) -> AsyncGenerator[str, None]:
    """
    Generate SSE events for streaming chat response.

    Args:
        user_id: Authenticated user ID
        request: Chat request with message and optional settings
        chat_service: Chat service for operations

    Yields:
        SSE formatted event strings
    """
    from src.agents.chat_agent import ChatAgent, agent_factory

    try:
        # Get or create session
        session_id = request.session_id
        if session_id:
            # Verify session ownership
            session = await chat_service.get_session(session_id, user_id)
        else:
            # Create new session
            session = await chat_service.create_session(
                user_id,
                ChatSessionCreate(model=request.model),
            )
            session_id = session.id

        # Save user message
        user_message = await chat_service.add_message(
            session_id=session_id,
            role=ChatRole.USER.value,
            content=request.message,
            user_id=user_id,
            model_used=request.model,
        )

        # Emit message created event
        yield f"event: message_created\ndata: {user_message.model_dump_json()}\n\n"

        # Fetch conversation history for context (last 10 messages)
        # This ensures the agent has context from previous messages
        messages_response = await chat_service.get_messages(
            session_id=session_id,
            user_id=user_id,
            limit=10,  # Keep last 10 messages for context
            offset=0,
        )

        # Build conversation history for agent context
        conversation_history = []
        if messages_response and hasattr(messages_response, 'messages'):
            # Sort messages by timestamp (oldest first)
            sorted_messages = sorted(messages_response.messages, key=lambda m: m.timestamp)

            # Build conversation context
            for msg in sorted_messages:
                conversation_history.append({
                    "role": msg.role,
                    "content": msg.content,
                })

        # Build the full prompt with conversation history
        if len(conversation_history) > 1:
            # If we have history, format it as context
            context_prompt = "Previous conversation:\n"
            for msg in conversation_history[:-1]:  # Exclude the current message
                role_label = "User" if msg["role"] == "user" else "Assistant"
                context_prompt += f"{role_label}: {msg['content']}\n\n"
            context_prompt += f"Current message:\nUser: {request.message}"
            agent_input = context_prompt
        else:
            # First message in session, no history needed
            agent_input = request.message

        from src.agents.chat_agent import MCPServerStreamableHttp, MCPServerStreamableHttpParams

        # Configure MCP server URL - connect to our local FastMCP server via HTTP
        # FastMCP with stateless_http=True exposes endpoint at /mcp/mcp
        MCP_SERVER_URL = f"http://localhost:{settings.PORT}/mcp/mcp"

        # Connect to our local MCP server via HTTP for tool support
        mcp_params = MCPServerStreamableHttpParams(url=MCP_SERVER_URL, headers=auth_headers)
        async with MCPServerStreamableHttp(
            params=mcp_params,
            name="creatorvault-mcp",
            client_session_timeout_seconds = 30.0
        ) as server:
            # Create agent with the connected MCP server
            agent = agent_factory.create_agent(
                session_id=session_id,
                user_id=user_id,
                model=request.model,
                temperature=request.temperature,
                mcp_servers=[server],
            )

            # Initialize variables to collect the full response
            full_assistant_content = ""

            # Run agent with conversation history for context
            async for event in agent.run(agent_input):
                # Collect the full assistant content
                if event["event"] == "token":
                    token_content = event["data"].get("token", "")
                    if token_content:
                        full_assistant_content += token_content

                    # Format as SSE - forward the token event as-is for real-time streaming
                    yield f"event: {event['event']}\ndata: {json.dumps(event['data'])}\n\n"
                elif event["event"] == "message":
                    content = event["data"].get("content", "")
                    if content:
                        full_assistant_content = content

                    # Format as SSE
                    yield f"event: {event['event']}\ndata: {json.dumps(event['data'])}\n\n"
                else:
                    # For all other events (tool_call, tool_result, etc.), just forward them
                    yield f"event: {event['event']}\ndata: {json.dumps(event['data'])}\n\n"

                # Track tool invocations
                if event["event"] == "tool_call":
                    try:
                        # Safely extract tool invocation data
                        tool_name = event["data"].get("tool_name", "") if isinstance(event["data"], dict) else ""
                        arguments = event["data"].get("arguments", {}) if isinstance(event["data"], dict) else {}

                        await chat_service.track_tool_invocation(
                            session_id=session_id,
                            tool_name=tool_name,
                            input_params=arguments,
                            message_id=user_message.id,
                        )
                    except Exception as tool_error:
                        logger.warning("Failed to track tool invocation", error=str(tool_error))

            # After streaming is complete, save the full assistant response to the database
            if full_assistant_content.strip():
                assistant_message = await chat_service.add_message(
                    session_id=session_id,
                    role=ChatRole.ASSISTANT.value,
                    content=full_assistant_content,
                    user_id=user_id,
                    parent_message_id=user_message.id,  # Link to the user's message
                    model_used=request.model,
                )

                # Emit the complete message as well so frontend knows it's saved
                yield f"event: message_created\ndata: {assistant_message.model_dump_json()}\n\n"

            # Always send completion event to signal end of stream
            yield f"event: stream_end\ndata: {json.dumps({'status': 'completed'})}\n\n"

    except Exception as e:
        logger.error("Stream error", error=str(e), user_id=user_id)
        # Always send error event with proper JSON
        yield f"event: error\ndata: {json.dumps({'error': str(e)})}\n\n"


@router.post("/stream")
async def stream_chat(
    request: ChatStreamRequest,
    current_user: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
    fastapi_request: Request = None,  # Get the FastAPI request to access headers
):
    """
    Stream chat response from AI agent using Server-Sent Events.

    This endpoint:
    1. Creates or continues a chat session
    2. Saves user message to database
    3. Streams AI response token-by-token
    4. Tracks MCP tool invocations

    Request Body:
        - message: User's message (required, max 32KB)
        - session_id: Optional session to continue
        - model: Optional model override
        - temperature: Optional temperature (0.0-2.0)
        - stream: Whether to stream response (default: true)

    Returns:
        StreamingResponse with SSE format

    Raises:
        401: Unauthorized
        400: Invalid input
        429: Rate limit exceeded
        500: Server error
    """
    # Validate content size
    if len(request.message) > settings.MAX_MESSAGE_CONTENT_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Message exceeds maximum size of {settings.MAX_MESSAGE_CONTENT_SIZE} bytes"
        )

    # Extract authorization header to pass to MCP server for authentication
    auth_headers = {}
    if fastapi_request:
        auth_header = fastapi_request.headers.get("authorization") or fastapi_request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            auth_headers["Authorization"] = auth_header

    chat_service = get_chat_service(db)

    return StreamingResponse(
        event_generator(current_user, request, chat_service, auth_headers),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # Disable nginx buffering
        },
    )


@router.post("/sessions")
async def create_chat_session(
    create_data: ChatSessionCreate,
    current_user: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
):
    """Create a new chat session."""
    chat_service = get_chat_service(db)
    return await chat_service.create_session(current_user, create_data)


@router.get("/sessions")
async def list_chat_sessions(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    is_active: bool = Query(default=None),
    current_user: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
):
    """List user's chat sessions with pagination."""
    chat_service = get_chat_service(db)
    return await chat_service.list_sessions(current_user, limit, offset, is_active)


@router.get("/sessions/{session_id}")
async def get_chat_session(
    session_id: UUID,
    current_user: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
):
    """Get a specific chat session."""
    chat_service = get_chat_service(db)
    return await chat_service.get_session(session_id, current_user)


@router.patch("/sessions/{session_id}")
async def update_chat_session(
    session_id: UUID,
    update_data: ChatSessionUpdate,
    current_user: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
):
    """Update a chat session."""
    chat_service = get_chat_service(db)
    return await chat_service.update_session(
        session_id,
        current_user,
        update_data,
    )


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_chat_session(
    session_id: UUID,
    current_user: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
):
    """Delete a chat session and all its messages."""
    chat_service = get_chat_service(db)
    await chat_service.delete_session(session_id, current_user)


@router.get("/sessions/{session_id}/messages")
async def get_chat_messages(
    session_id: UUID,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
):
    """Get messages for a chat session."""
    chat_service = get_chat_service(db)
    return await chat_service.get_messages(session_id, current_user, limit, offset)
