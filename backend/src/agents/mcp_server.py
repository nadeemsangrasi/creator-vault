"""MCP Server implementation for CreatorVault idea management tools with dynamic registration."""
from contextlib import asynccontextmanager
from typing import AsyncIterator, Dict, Callable, Any
from datetime import datetime, timezone
from uuid import UUID, uuid4
import anyio
import os
import json

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.server.streamable_http_manager import StreamableHTTPSessionManager
from mcp.types import Tool, TextContent

from src.core.config import get_settings
from src.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

# Create MCP server instance
server = Server("creatorvault-mcp")

# Tool Registry for dynamic registration
class ToolRegistry:
    """Registry for dynamically managing MCP tools."""

    def __init__(self):
        self._tools: Dict[str, dict] = {}
        self._handlers: Dict[str, Callable] = {}

    def register_tool(self, name: str, tool_def: dict, handler: Callable):
        """Register a new tool with its definition and handler."""
        self._tools[name] = tool_def
        self._handlers[name] = handler
        logger.info(f"MCP tool registered: {name}")

    def get_tool(self, name: str) -> dict:
        """Get tool definition by name."""
        return self._tools.get(name)

    def get_handler(self, name: str) -> Callable:
        """Get tool handler by name."""
        return self._handlers.get(name)

    def list_tools(self) -> list:
        """List all registered tools."""
        return list(self._tools.values())

    def tool_names(self) -> list:
        """List all registered tool names."""
        return list(self._tools.keys())

# Create global tool registry instance
tool_registry = ToolRegistry()


# Handler functions (defined first so they can be referenced)
async def _handle_create_idea(service: 'IdeaService', arguments: dict, user_id: str) -> list[TextContent]:
    """Handle create_idea tool invocation."""
    try:
        # Parse arguments
        tags = arguments.get("tags", [])
        stage = arguments.get("stage", "idea")
        priority = arguments.get("priority", "medium")
        due_date = arguments.get("due_date")

        if due_date:
            from datetime import datetime
            due_date = datetime.fromisoformat(due_date.replace("Z", "+00:00"))

        # Import needed types inside the function to avoid circular imports
        from src.schemas.idea import IdeaCreate
        from src.models.idea import StageEnum, PriorityEnum

        # Create idea
        idea_data = IdeaCreate(
            title=arguments["title"],
            notes=arguments["description"],  # Map "description" from MCP to "notes" in schema
            tags=tags if tags else [],  # Ensure it's a list
            stage=StageEnum(stage),
            priority=PriorityEnum(priority),
            due_date=due_date,
        )

        result = await service.create_idea(user_id, idea_data)

        return [TextContent(
            type="text",
            text=json.dumps({
                "success": True,
                "idea": {
                    "id": str(result.id),
                    "title": result.title,
                    "description": result.notes,  # Return as "description" for consistency
                    "tags": result.tags,
                    "stage": result.stage,
                    "priority": result.priority,
                    "created_at": result.created_at.isoformat(),
                }
            })
        )]

    except Exception as e:
        return [TextContent(type="text", text=f"Error creating idea: {str(e)}")]


async def _handle_get_ideas(service: 'IdeaService', arguments: dict, user_id: str) -> list[TextContent]:
    """Handle get_ideas tool invocation."""
    try:
        # Parse arguments
        limit = arguments.get("limit", 20)
        offset = arguments.get("offset", 0)
        stage = arguments.get("stage")
        priority = arguments.get("priority")
        tags = arguments.get("tags")

        # Import needed types inside the function to avoid circular imports
        from src.models.idea import StageEnum, PriorityEnum

        # Convert enums
        if stage:
            stage = StageEnum(stage)
        if priority:
            priority = PriorityEnum(priority)

        result = await service.list_ideas(
            user_id=user_id,
            limit=limit,
            offset=offset,
            stage=stage,
            priority=priority,
            tags=tags,
        )

        ideas_data = [{
            "id": str(idea.id),
            "title": idea.title,
            "description": idea.notes,  # Return as "description" for consistency
            "tags": idea.tags,
            "stage": idea.stage,
            "priority": idea.priority,
            "created_at": idea.created_at.isoformat(),
        } for idea in result.items]

        return [TextContent(
            type="text",
            text=json.dumps({
                "success": True,
                "ideas": ideas_data,
                "total": result.total,
                "has_more": result.has_more,
            })
        )]

    except Exception as e:
        return [TextContent(type="text", text=f"Error getting ideas: {str(e)}")]


async def _handle_update_idea(service: 'IdeaService', arguments: dict, user_id: str) -> list[TextContent]:
    """Handle update_idea tool invocation."""
    try:
        idea_id = UUID(arguments["idea_id"])

        # Import needed types inside the function to avoid circular imports
        from src.schemas.idea import IdeaUpdate
        from src.models.idea import StageEnum, PriorityEnum

        # Build update data
        update_fields = {}
        if "title" in arguments:
            update_fields["title"] = arguments["title"]
        if "description" in arguments:
            update_fields["notes"] = arguments["description"]  # Map "description" from MCP to "notes" in schema
        if "tags" in arguments:
            update_fields["tags"] = arguments["tags"] if arguments["tags"] is not None else []  # Ensure it's a list
        if "stage" in arguments:
            update_fields["stage"] = StageEnum(arguments["stage"])
        if "priority" in arguments:
            update_fields["priority"] = PriorityEnum(arguments["priority"])
        if "due_date" in arguments:
            from datetime import datetime
            update_fields["due_date"] = datetime.fromisoformat(arguments["due_date"].replace("Z", "+00:00"))

        update_data = IdeaUpdate(**update_fields)

        result = await service.update_idea(idea_id, user_id, update_data)

        return [TextContent(
            type="text",
            text=json.dumps({
                "success": True,
                "idea": {
                    "id": str(result.id),
                    "title": result.title,
                    "description": result.notes,  # Return as "description" for consistency
                    "tags": result.tags,
                    "stage": result.stage,
                    "priority": result.priority,
                    "updated_at": result.updated_at.isoformat(),
                }
            })
        )]

    except Exception as e:
        return [TextContent(type="text", text=f"Error updating idea: {str(e)}")]


async def _handle_delete_idea(service: 'IdeaService', arguments: dict, user_id: str) -> list[TextContent]:
    """Handle delete_idea tool invocation."""
    try:
        idea_id = UUID(arguments["idea_id"])

        await service.delete_idea(idea_id, user_id)

        return [TextContent(
            type="text",
            text=json.dumps({
                "success": True,
                "message": "Idea deleted successfully",
                "idea_id": str(idea_id),
            })
        )]

    except Exception as e:
        return [TextContent(type="text", text=f"Error deleting idea: {str(e)}")]


async def _handle_search_ideas(service: 'IdeaService', arguments: dict, user_id: str) -> list[TextContent]:
    """Handle search_ideas tool invocation."""
    try:
        query = arguments["query"]
        limit = arguments.get("limit", 20)
        offset = arguments.get("offset", 0)
        stage = arguments.get("stage")
        priority = arguments.get("priority")
        tags = arguments.get("tags")

        # Import needed types inside the function to avoid circular imports
        from src.models.idea import StageEnum, PriorityEnum

        if stage:
            stage = StageEnum(stage)
        if priority:
            priority = PriorityEnum(priority)

        result = await service.list_ideas(
            user_id=user_id,
            limit=limit,
            offset=offset,
            search=query,
            stage=stage,
            priority=priority,
            tags=tags,
        )

        ideas_data = [{
            "id": str(idea.id),
            "title": idea.title,
            "description": idea.notes,  # Return as "description" for consistency
            "tags": idea.tags,
            "stage": idea.stage,
            "priority": idea.priority,
            "created_at": idea.created_at.isoformat(),
        } for idea in result.items]

        return [TextContent(
            type="text",
            text=json.dumps({
                "success": True,
                "ideas": ideas_data,
                "total": result.total,
                "query": query,
            })
        )]

    except Exception as e:
        return [TextContent(type="text", text=f"Error searching ideas: {str(e)}")]


# Register all CreatorVault idea management tools
def _register_creatorvault_tools():
    """Register all CreatorVault idea management tools in the registry."""

    # create_idea tool
    tool_registry.register_tool(
        name="create_idea",
        tool_def=Tool(
            name="create_idea",
            description="Create a new content idea with title, description, tags, stage, and priority",
            inputSchema={
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Title or headline of the idea"},
                    "description": {"type": "string", "description": "Detailed description of the content idea"},
                    "tags": {"type": "array", "items": {"type": "string"}, "description": "Tags for categorizing (blog, video, podcast, etc.)"},
                    "stage": {"type": "string", "enum": ["idea", "outline", "draft", "published"], "description": "Content development stage"},
                    "priority": {"type": "string", "enum": ["high", "medium", "low"], "description": "Priority level"},
                    "due_date": {"type": "string", "format": "date-time", "description": "Optional deadline (ISO 8601 UTC)"}
                },
                "required": ["title", "description"]
            },
        ),
        handler=_handle_create_idea
    )

    # get_ideas tool
    tool_registry.register_tool(
        name="get_ideas",
        tool_def=Tool(
            name="get_ideas",
            description="Retrieve user's content ideas with optional filtering and pagination",
            inputSchema={
                "type": "object",
                "properties": {
                    "limit": {"type": "integer", "minimum": 1, "maximum": 100, "description": "Maximum ideas to return"},
                    "offset": {"type": "integer", "minimum": 0, "description": "Offset for pagination"},
                    "stage": {"type": "string", "enum": ["idea", "outline", "draft", "published"], "description": "Filter by stage"},
                    "priority": {"type": "string", "enum": ["high", "medium", "low"], "description": "Filter by priority"},
                    "tags": {"type": "array", "items": {"type": "string"}, "description": "Filter by tags (OR logic)"}
                },
            },
        ),
        handler=_handle_get_ideas
    )

    # update_idea tool
    tool_registry.register_tool(
        name="update_idea",
        tool_def=Tool(
            name="update_idea",
            description="Update an existing content idea's properties",
            inputSchema={
                "type": "object",
                "properties": {
                    "idea_id": {"type": "string", "format": "uuid", "description": "Unique idea ID to update"},
                    "title": {"type": "string", "description": "New title"},
                    "description": {"type": "string", "description": "New description"},
                    "tags": {"type": "array", "items": {"type": "string"}, "description": "New tags"},
                    "stage": {"type": "string", "enum": ["idea", "outline", "draft", "published"], "description": "New stage"},
                    "priority": {"type": "string", "enum": ["high", "medium", "low"], "description": "New priority"},
                    "due_date": {"type": "string", "format": "date-time", "description": "New deadline"}
                },
                "required": ["idea_id"]
            },
        ),
        handler=_handle_update_idea
    )

    # delete_idea tool
    tool_registry.register_tool(
        name="delete_idea",
        tool_def=Tool(
            name="delete_idea",
            description="Delete a content idea by ID",
            inputSchema={
                "type": "object",
                "properties": {
                    "idea_id": {"type": "string", "format": "uuid", "description": "Unique idea ID to delete"}
                },
                "required": ["idea_id"]
            },
        ),
        handler=_handle_delete_idea
    )

    # search_ideas tool
    tool_registry.register_tool(
        name="search_ideas",
        tool_def=Tool(
            name="search_ideas",
            description="Search ideas by keywords in title and description",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search term to match against titles and descriptions"},
                    "limit": {"type": "integer", "minimum": 1, "maximum": 100, "description": "Maximum results"},
                    "offset": {"type": "integer", "minimum": 0, "description": "Offset for pagination"},
                    "stage": {"type": "string", "enum": ["idea", "outline", "draft", "published"], "description": "Filter by stage"},
                    "priority": {"type": "string", "enum": ["high", "medium", "low"], "description": "Filter by priority"},
                    "tags": {"type": "array", "items": {"type": "string"}, "description": "Filter by tags"}
                },
                "required": ["query"]
            },
        ),
        handler=_handle_search_ideas
    )


@server.list_tools()
async def list_tools() -> list[Tool]:
    """
    List available MCP tools from the dynamic registry.

    Returns:
        List of Tool objects describing available operations
    """
    return tool_registry.list_tools()


@server.call_tool()
async def handle_tool(name: str, arguments: dict) -> list[TextContent]:
    """
    Handle MCP tool invocations for idea management using dynamic registry.

    Args:
        name: Tool name
        arguments: Tool arguments as JSON dict

    Returns:
        List of TextContent with tool result or error
    """
    from src.repositories.idea_repository import IdeaRepository
    from src.services.idea_service import IdeaService
    from src.schemas.idea import IdeaCreate, IdeaUpdate
    from src.models.idea import StageEnum, PriorityEnum
    from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
    from sqlalchemy.pool import NullPool
    from src.core.database import close_db_connection

    try:
        # Get user_id from context (passed via request metadata in production)
        user_id = arguments.pop("_user_id", None)

        if not user_id:
            return [TextContent(type="text", text="Error: User authentication required")]

        # Look up the tool handler in the registry
        handler = tool_registry.get_handler(name)
        if not handler:
            return [TextContent(type="text", text=f"Error: Unknown tool '{name}'")]

        # Create database session
        engine = create_async_engine(
            settings.DATABASE_URL,
            poolclass=NullPool,  # Use NullPool for MCP server lifecycle
        )
        async_session = async_sessionmaker(engine, expire_on_commit=False)

        async with async_session() as session:
            repository = IdeaRepository(session)
            service = IdeaService(repository)

            # Call the appropriate handler function from the registry
            return await handler(service, arguments, user_id)

    except Exception as e:
        logger.error("MCP tool error", tool=name, error=str(e))
        return [TextContent(type="text", text=f"Error: {str(e)}")]


# Initialize the tool registry with CreatorVault tools after function definitions
_register_creatorvault_tools()


async def run_stdio():
    """Run MCP server with stdio transport (for local testing)."""
    logger.info("Starting MCP server with stdio transport")

    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options(),
        )


def run_http():
    """Run MCP server with HTTP transport (for production)."""
    import uvicorn
    from starlette.applications import Starlette
    from starlette.routing import Mount
    from starlette.middleware import Middleware
    from starlette.middleware.cors import CORSMiddleware

    logger.info("Starting MCP server with HTTP transport")

    session_manager = StreamableHTTPSessionManager(app=server)

    middleware = [
        Middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_methods=["*"],
            allow_headers=["*"],
        )
    ]

    @asynccontextmanager
    async def lifespan(app: Starlette) -> AsyncIterator[None]:
        async with session_manager.run():
            yield

    app = Starlette(
        routes=[Mount("/mcp", app=session_manager.handle_request)],
        middleware=middleware,
        lifespan=lifespan,
    )

    uvicorn.run(
        app,
        host=settings.MCP_SERVER_HOST,
        port=settings.MCP_SERVER_PORT,
        log_level=settings.LOG_LEVEL.lower(),
    )


if __name__ == "__main__":
    import sys

    transport = sys.argv[1] if len(sys.argv) > 1 else "stdio"

    if transport == "http":
        run_http()
    else:
        anyio.run(run_stdio)