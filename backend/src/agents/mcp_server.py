"""
FastMCP Server for CreatorVault - Idea Management Tools

This module provides MCP tools for AI agents to manage content ideas.
Uses FastMCP with stateless_http=True for HTTP transport integration with FastAPI.

Usage:
- Mount in FastAPI: app.mount("/mcp", mcp.streamable_http_app())
- Agent connects via: MCPServerStreamableHttp(params={"url": "http://localhost:8000/mcp/mcp"})
"""
import contextvars
from datetime import datetime
from uuid import UUID
from typing import Optional

from mcp.server.fastmcp import FastMCP, Context
from mcp.server.auth.settings import AuthSettings
from fastmcp.exceptions import ToolError
from fastmcp.dependencies import Depends
from fastmcp.server.dependencies import get_access_token
# Import AccessToken from fastmcp only
from fastmcp.server.auth.auth import AccessToken
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.pool import NullPool
from pydantic import AnyHttpUrl


from src.core.config import get_settings
from src.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

from mcp.server.auth.provider import ProviderTokenVerifier

# Create a custom token verifier for Better Auth JWT tokens
class BetterAuthTokenVerifier(ProviderTokenVerifier):
    """Custom token verifier for Better Auth JWT tokens."""

    def __init__(self, secret_key: str):
        self.secret_key = secret_key

    async def verify_token(self, token: str) -> AccessToken:
        """Verify JWT token from Better Auth and return AccessToken."""
        try:
            import jwt
            from src.core.config import get_settings
            settings = get_settings()

            # Handle potential "Bearer " prefix in the token
            if token.startswith("Bearer "):
                token = token[7:]

            # Decode the JWT token using Better Auth secret
            decoded = jwt.decode(
                token,
                settings.BETTER_AUTH_SECRET,
                algorithms=["HS256"],
                options={
                    "verify_signature": True,
                    "verify_exp": True,
                    "verify_nbf": False,
                    "verify_iat": True,
                    "verify_aud": False,  # Better Auth may not set audience
                    "verify_iss": False,  # Better Auth may not set issuer
                }
            )

            # Extract user information from the decoded token
            # Better Auth tokens typically have 'userId' or 'sub' as the user identifier
            user_id = decoded.get("sub") or decoded.get("userId") or decoded.get("id")
            expires_at = decoded.get("exp")

            # Create and return an AccessToken object
            return AccessToken(
                token=token,
                client_id=user_id or "unknown",  # Use user_id as client_id, or "unknown" if not available
                scopes=["read", "write"],  # Default scopes for authenticated users
                expires_at=expires_at
            )
        except jwt.ExpiredSignatureError:
            logger.warning("Token verification failed: expired signature")
            return AccessToken(
                token=token,
                client_id="invalid",
                scopes=[],  # No scopes for invalid tokens
                expires_at=0  # Expired token
            )
        except jwt.InvalidTokenError as e:
            logger.error(f"Token verification failed: {e}")
            return AccessToken(
                token=token,
                client_id="invalid",
                scopes=[],  # No scopes for invalid tokens
                expires_at=0  # Expired token
            )
        except Exception as e:
            logger.error(f"Token verification failed: {e}")
            return AccessToken(
                token=token,
                client_id="invalid",
                scopes=[],  # No scopes for invalid tokens
                expires_at=0  # Expired token
            )

# Configure authentication settings for FastMCP
# Using OAuth-style configuration required by current FastMCP version
# issuer_url should point to where Better Auth issues tokens (production frontend)
# resource_server_url should point to where the MCP server is accessible
auth_settings = AuthSettings(
    issuer_url=AnyHttpUrl("https://creator-vault-ten.vercel.app"),  # Better Auth issuer (production frontend)
    resource_server_url=AnyHttpUrl(f"http://localhost:{settings.MCP_SERVER_PORT}")  # MCP server URL
)

# Create custom token verifier
token_verifier = BetterAuthTokenVerifier(settings.BETTER_AUTH_SECRET)

# Create FastMCP server with authentication settings and token verifier
mcp = FastMCP("CreatorVault MCP Server", auth=auth_settings, token_verifier=token_verifier, stateless_http=True)
# ============================================================
# Tool Definitions using FastMCP @mcp.tool() decorator
# Aligned with backend API routes in ideas.py
# ============================================================

@mcp.tool()
async def create_idea(
    title: str,
    notes: Optional[str] = None,
    tags: Optional[list[str]] = None,
    stage: str = "idea",
    priority: str = "medium",
    due_date: Optional[str] = None,
    ctx: Context = None,
) -> dict:
    """
    Create a new content idea.

    Args:
        title: Title or headline of the idea (required, 1-200 chars)
        notes: Detailed notes or description (optional, max 5000 chars)
        tags: Content type tags for categorizing (blog, video, podcast, etc.)
        stage: Content development stage - idea, outline, draft, or published
        priority: Priority level - high, medium, or low
        due_date: Optional deadline in ISO 8601 format (e.g., 2026-01-15T00:00:00Z)
        ctx: FastMCP Context containing user authentication (injected automatically)

    Returns:
        Created idea with id, title, notes, tags, stage, priority, and timestamps
    """
    # Get the authenticated user's access token using the official approach
    user_id = check_authentication()


    if not title or not title.strip():
        raise ToolError("Title is required and cannot be empty")

    try:
        from src.schemas.idea import IdeaCreate
        from src.models.idea import StageEnum, PriorityEnum
        from src.repositories.idea_repository import IdeaRepository
        from src.services.idea_service import IdeaService

        # Validate stage and priority
        try:
            stage_enum = StageEnum(stage)
        except ValueError:
            raise ToolError(f"Invalid stage: {stage}. Must be one of: idea, outline, draft, published")

        try:
            priority_enum = PriorityEnum(priority)
        except ValueError:
            raise ToolError(f"Invalid priority: {priority}. Must be one of: high, medium, low")

        # Parse due_date if provided
        parsed_due_date = None
        if due_date:
            try:
                parsed_due_date = datetime.fromisoformat(due_date.replace("Z", "+00:00"))
            except ValueError:
                raise ToolError(f"Invalid due_date format: {due_date}. Use ISO 8601 format.")

        # Create database session
        engine = create_async_engine(settings.DATABASE_URL, poolclass=NullPool)
        async_session = async_sessionmaker(engine, expire_on_commit=False)

        async with async_session() as session:
            repository = IdeaRepository(session)
            service = IdeaService(repository)

            idea_data = IdeaCreate(
                title=title.strip(),
                notes=notes,
                tags=tags or [],
                stage=stage_enum,
                priority=priority_enum,
                due_date=parsed_due_date,
            )

            result = await service.create_idea(user_id, idea_data)
            await session.commit()  # Commit the transaction

            return {
                "id": str(result.id),
                "user_id": result.user_id,
                "title": result.title,
                "notes": result.notes,
                "tags": result.tags,
                "stage": result.stage,
                "priority": result.priority,
                "due_date": result.due_date.isoformat() if result.due_date else None,
                "created_at": result.created_at.isoformat(),
                "updated_at": result.updated_at.isoformat(),
            }

    except ToolError:
        raise
    except Exception as e:
        logger.error("Error creating idea", error=str(e))
        raise ToolError(f"Failed to create idea: {str(e)}")


@mcp.tool()
async def get_idea(
    idea_id: str,
    ctx: Context = None,
) -> dict:
    """
    Get a single idea by its ID.

    Args:
        idea_id: The unique UUID of the idea to retrieve
        ctx: FastMCP Context containing user authentication (injected automatically)

    Returns:
        Idea details including id, title, notes, tags, stage, priority, and timestamps
    """
    # Get the authenticated user's access token using the official approach
    user_id = check_authentication()

    try:
        from src.repositories.idea_repository import IdeaRepository
        from src.services.idea_service import IdeaService

        # Validate UUID format
        try:
            idea_uuid = UUID(idea_id)
        except ValueError:
            raise ToolError(f"Invalid idea_id format: {idea_id}. Must be a valid UUID.")

        # Create database session
        engine = create_async_engine(settings.DATABASE_URL, poolclass=NullPool)
        async_session = async_sessionmaker(engine, expire_on_commit=False)

        async with async_session() as session:
            repository = IdeaRepository(session)
            service = IdeaService(repository)

            result = await service.get_idea(idea_uuid, user_id)

            return {
                "id": str(result.id),
                "user_id": result.user_id,
                "title": result.title,
                "notes": result.notes,
                "tags": result.tags,
                "stage": result.stage,
                "priority": result.priority,
                "due_date": result.due_date.isoformat() if result.due_date else None,
                "created_at": result.created_at.isoformat(),
                "updated_at": result.updated_at.isoformat(),
            }

    except ToolError:
        raise
    except Exception as e:
        logger.error("Error getting idea", error=str(e), idea_id=idea_id)
        raise ToolError(f"Failed to get idea: {str(e)}")


@mcp.tool()
async def list_ideas(
    limit: int = 20,
    offset: int = 0,
    search: Optional[str] = None,
    stage: Optional[str] = None,
    priority: Optional[str] = None,
    tags: Optional[list[str]] = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    ctx: Context = None,
) -> dict:
    """
    List ideas with filtering, search, sorting, and pagination.

    Args:
        limit: Maximum ideas to return (1-100, default 20)
        offset: Number of results to skip for pagination (default 0)
        search: Keyword search in title and notes
        stage: Filter by stage - idea, outline, draft, or published
        priority: Filter by priority - high, medium, or low
        tags: Filter by tags (OR logic - matches any tag)
        sort_by: Sort field - created_at, updated_at, title, priority, or stage
        sort_order: Sort order - asc or desc
        ctx: FastMCP Context containing user authentication (injected automatically)

    Returns:
        Paginated list with items, total count, limit, offset, and has_more flag
    """
    # Get the authenticated user's access token using the official approach
    user_id = check_authentication()

    try:
        from src.models.idea import StageEnum, PriorityEnum
        from src.repositories.idea_repository import IdeaRepository
        from src.services.idea_service import IdeaService

        # Validate and clamp limit
        limit = max(1, min(limit, 100))
        offset = max(0, offset)

        # Validate stage if provided
        stage_enum = None
        if stage:
            try:
                stage_enum = StageEnum(stage)
            except ValueError:
                raise ToolError(f"Invalid stage: {stage}. Must be one of: idea, outline, draft, published")

        # Validate priority if provided
        priority_enum = None
        if priority:
            try:
                priority_enum = PriorityEnum(priority)
            except ValueError:
                raise ToolError(f"Invalid priority: {priority}. Must be one of: high, medium, low")

        # Validate sort_by
        valid_sort_fields = ["created_at", "updated_at", "title", "priority", "stage"]
        if sort_by not in valid_sort_fields:
            raise ToolError(f"Invalid sort_by: {sort_by}. Must be one of: {', '.join(valid_sort_fields)}")

        # Validate sort_order
        if sort_order not in ["asc", "desc"]:
            raise ToolError(f"Invalid sort_order: {sort_order}. Must be 'asc' or 'desc'")

        # Create database session
        engine = create_async_engine(settings.DATABASE_URL, poolclass=NullPool)
        async_session = async_sessionmaker(engine, expire_on_commit=False)

        async with async_session() as session:
            repository = IdeaRepository(session)
            service = IdeaService(repository)

            result = await service.list_ideas(
                user_id=user_id,
                limit=limit,
                offset=offset,
                search=search,
                stage=stage_enum,
                priority=priority_enum,
                tags=tags,
                sort_by=sort_by,
                sort_order=sort_order,
            )

            ideas_data = [{
                "id": str(idea.id),
                "user_id": idea.user_id,
                "title": idea.title,
                "notes": idea.notes,
                "tags": idea.tags,
                "stage": idea.stage,
                "priority": idea.priority,
                "due_date": idea.due_date.isoformat() if idea.due_date else None,
                "created_at": idea.created_at.isoformat(),
                "updated_at": idea.updated_at.isoformat(),
            } for idea in result.items]

            return {
                "items": ideas_data,
                "total": result.total,
                "limit": result.limit,
                "offset": result.offset,
                "has_more": result.has_more,
            }

    except ToolError:
        raise
    except Exception as e:
        logger.error("Error listing ideas", error=str(e))
        raise ToolError(f"Failed to list ideas: {str(e)}")


@mcp.tool()
async def update_idea(
    idea_id: str,
    title: Optional[str] = None,
    notes: Optional[str] = None,
    tags: Optional[list[str]] = None,
    stage: Optional[str] = None,
    priority: Optional[str] = None,
    due_date: Optional[str] = None,
    ctx: Context = None,
) -> dict:
    """
    Update an existing idea (partial update - only provided fields are changed).

    Args:
        idea_id: The unique UUID of the idea to update
        title: New title (1-200 chars)
        notes: New notes/description (max 5000 chars)
        tags: New tags list
        stage: New stage - idea, outline, draft, or published
        priority: New priority - high, medium, or low
        due_date: New deadline in ISO 8601 format
        ctx: FastMCP Context containing user authentication (injected automatically)

    Returns:
        Updated idea with all fields
    """
    # Get the authenticated user's access token using the official approach
    user_id = check_authentication()

    try:
        from src.schemas.idea import IdeaUpdate
        from src.models.idea import StageEnum, PriorityEnum
        from src.repositories.idea_repository import IdeaRepository
        from src.services.idea_service import IdeaService

        # Validate UUID format
        try:
            idea_uuid = UUID(idea_id)
        except ValueError:
            raise ToolError(f"Invalid idea_id format: {idea_id}. Must be a valid UUID.")

        # Build update data with validation
        update_fields = {}

        if title is not None:
            if not title.strip():
                raise ToolError("Title cannot be empty")
            update_fields["title"] = title.strip()

        if notes is not None:
            update_fields["notes"] = notes

        if tags is not None:
            update_fields["tags"] = tags

        if stage is not None:
            try:
                update_fields["stage"] = StageEnum(stage)
            except ValueError:
                raise ToolError(f"Invalid stage: {stage}. Must be one of: idea, outline, draft, published")

        if priority is not None:
            try:
                update_fields["priority"] = PriorityEnum(priority)
            except ValueError:
                raise ToolError(f"Invalid priority: {priority}. Must be one of: high, medium, low")

        if due_date is not None:
            try:
                update_fields["due_date"] = datetime.fromisoformat(due_date.replace("Z", "+00:00"))
            except ValueError:
                raise ToolError(f"Invalid due_date format: {due_date}. Use ISO 8601 format.")

        if not update_fields:
            raise ToolError("At least one field must be provided for update")

        # Create database session
        engine = create_async_engine(settings.DATABASE_URL, poolclass=NullPool)
        async_session = async_sessionmaker(engine, expire_on_commit=False)

        async with async_session() as session:
            repository = IdeaRepository(session)
            service = IdeaService(repository)

            update_data = IdeaUpdate(**update_fields)
            result = await service.update_idea(idea_uuid, user_id, update_data)
            await session.commit()  # Commit the transaction

            return {
                "id": str(result.id),
                "user_id": result.user_id,
                "title": result.title,
                "notes": result.notes,
                "tags": result.tags,
                "stage": result.stage,
                "priority": result.priority,
                "due_date": result.due_date.isoformat() if result.due_date else None,
                "created_at": result.created_at.isoformat(),
                "updated_at": result.updated_at.isoformat(),
            }

    except ToolError:
        raise
    except Exception as e:
        logger.error("Error updating idea", error=str(e), idea_id=idea_id)
        raise ToolError(f"Failed to update idea: {str(e)}")


@mcp.tool()
async def delete_idea(
    idea_id: str,
    ctx: Context = None,
) -> dict:
    """
    Delete an idea by its ID.

    Args:
        idea_id: The unique UUID of the idea to delete
        ctx: FastMCP Context containing user authentication (injected automatically)

    Returns:
        Confirmation message with the deleted idea_id
    """
    # Get the authenticated user's access token using the official approach
    user_id = check_authentication()

    try:
        from src.repositories.idea_repository import IdeaRepository
        from src.services.idea_service import IdeaService

        # Validate UUID format
        try:
            idea_uuid = UUID(idea_id)
        except ValueError:
            raise ToolError(f"Invalid idea_id format: {idea_id}. Must be a valid UUID.")

        # Create database session
        engine = create_async_engine(settings.DATABASE_URL, poolclass=NullPool)
        async_session = async_sessionmaker(engine, expire_on_commit=False)

        async with async_session() as session:
            repository = IdeaRepository(session)
            service = IdeaService(repository)

            await service.delete_idea(idea_uuid, user_id)
            await session.commit()  # Commit the transaction

            return {
                "message": "Idea deleted successfully",
                "idea_id": idea_id,
            }

    except ToolError:
        raise
    except Exception as e:
        logger.error("Error deleting idea", error=str(e), idea_id=idea_id)
        raise ToolError(f"Failed to delete idea: {str(e)}")


def check_authentication():
    # Get the authenticated user's access token using the official approach
    token : AccessToken = get_access_token()
    user_id = token.client_id

    if token is None:
        raise ToolError("Authentication token is required")

    if not user_id:
        raise ToolError("User authentication required")
    
    if user_id == "invalid":
        raise ToolError("Please provide valid token")
    
    return user_id

    