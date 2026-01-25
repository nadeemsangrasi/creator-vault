"""Chat agent implementation using OpenAI Agents SDK with streaming and MCP tools."""
from datetime import datetime, timezone
from uuid import UUID
from typing import AsyncGenerator, Optional, Any
import json
import asyncio
import time

from openai import AsyncOpenAI
try:
    from agents import (
        Agent,
        Runner,
        OpenAIChatCompletionsModel,
        ModelSettings,
        ItemHelpers,
        set_tracing_disabled,
    )
    from agents.mcp import MCPServerStreamableHttp, MCPServerStreamableHttpParams
    from openai.types.responses import ResponseTextDeltaEvent

    # Disable tracing for performance
    set_tracing_disabled(disabled=True)
except ImportError as e:
    # Fallback for when agents SDK is not available during testing
    Agent = None
    Runner = None
    OpenAIChatCompletionsModel = None
    ModelSettings = None
    ItemHelpers = None
    MCPServerStreamableHttp = None
    MCPServerStreamableHttpParams = None
    ResponseTextDeltaEvent = None
    set_tracing_disabled = None

from src.core.config import get_settings
from src.core.logging import get_logger
from src.services.qwen_token_manager import get_token_manager

logger = get_logger(__name__)
settings = get_settings()


class ChatAgent:
    """
    Chat agent using OpenAI Agents SDK for streaming conversations.

    Supports:
    - Qwen API with automatic token refresh
    - MCP tool integration for idea management
    - Streaming responses via Server-Sent Events
    - Session-based conversation context
    - Automatic token refresh before expiry
    """

    def __init__(
        self,
        session_id: Optional[UUID] = None,
        user_id: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        mcp_servers: Optional[list] = None,
    ):
        """
        Initialize chat agent with configuration.

        Args:
            session_id: Chat session ID for context
            user_id: User ID for authorization and tool access
            model: Override model name (e.g., 'qwen3-coder-plus', 'qwen3-math')
            temperature: Override temperature (0.0-2.0)
            mcp_servers: Optional list of MCP server connections
        """

        self.session_id = session_id
        self.user_id = user_id

        # Default to specified model, then fallback to Qwen from settings
        self.model = model or settings.QWEN_MODEL
        self.temperature = temperature or settings.CHAT_TEMPERATURE

        # Track token validity
        self._last_token_check: float = 0
        # Use the refresh threshold from settings (convert from milliseconds to seconds for internal use)
        self.token_refresh_threshold = settings.QWEN_REFRESH_THRESHOLD_MS // 1000  # Refresh if token expires within this many seconds

        # Initialize client as None - it will be created when needed
        self._client = None

        # Store mcp_servers for later use
        self.mcp_servers = mcp_servers

        # Initialize agent as None - it will be created when needed
        self._agent = None

        logger.info(
            "Qwen chat agent initialized",
            session_id=str(session_id) if session_id else None,
            user_id=user_id,
            model=self.model,
        )

    async def _get_valid_client(self) -> AsyncOpenAI:
        """Get a client with valid token, refreshing if necessary."""
        current_time = time.time()

        # Check if we need to refresh the client (every 10 minutes or if token might be expired)
        if (self._client is None or current_time - self._last_token_check > 600):  # 10 minutes

            token_manager = await get_token_manager()
            token_data = await token_manager.ensure_valid_token()

            if not token_data or not token_data.get("access_token"):
                raise ValueError("Unable to obtain valid Qwen access token")

            # Check if token expires soon (within refresh threshold)
            now_ms = int(current_time * 1000)
            token_expires_soon = (token_data["expiry_date"] - now_ms) <= (self.token_refresh_threshold * 1000)

            if token_expires_soon or self._client is None:
                # Create new client with fresh Qwen token
                self._client = AsyncOpenAI(
                    api_key=token_data["access_token"],
                    base_url=settings.QWEN_BASE_URL,
                    timeout=settings.OPENAI_API_TIMEOUT,
                    max_retries=3,
                )

                logger.info("Created new OpenAI client with fresh Qwen token")

            self._last_token_check = current_time

        return self._client


    async def _create_agent(self, mcp_servers: Optional[list] = None) -> Any:
        """Create agent with system instructions and MCP servers."""
        if Agent is None:
            raise ImportError("OpenAI Agents SDK not available. Please install with: uv add openai-agents")

        # Get a valid client (this handles token refresh if needed)
        client = await self._get_valid_client()

        # Build optimized system prompt for content creation assistant
        system_prompt = self._build_optimized_system_prompt()

        # Configure run witth streaming
        try:
            model_settings = ModelSettings(
                temperature=self.temperature,
                max_tokens=settings.CHAT_MAX_TOKENS,
                truncation_strategy="auto",
            )
        except:
            # Fallback model settings
            model_settings = None

        # Create the agent
        agent = Agent(
            name="QwenCreatorVaultAssistant",
            instructions=system_prompt,
            model=self._create_model(client),  # Pass the validated client
             model_settings=model_settings,
            mcp_servers=mcp_servers or [],
        )

        return agent

    def _create_model(self, client: AsyncOpenAI) -> Any:
        """Create chat model with configuration."""
        if OpenAIChatCompletionsModel is None:
            raise ImportError("OpenAI Agents SDK not available. Please install with: uv add openai-agents")

        return OpenAIChatCompletionsModel(
            model=self.model,
            openai_client=client,  # Use the passed client which has valid tokens
        )

    def _build_optimized_system_prompt(self) -> str:
        """Build optimized system prompt for content creation assistant with MCP tools."""
        return """You are CreatorVault Assistant, an expert content creation AI integrated with CreatorVault's idea management system.

CORE IDENTITY:
- You are a professional content strategist and creative partner
- You have direct access to the user's content idea database through specialized tools
- Your role is to enhance, organize, and expand the user's content pipeline

MCP TOOLS AVAILABLE (user authentication is handled automatically):
- create_idea: Create new content ideas with title, notes, tags, stage, and priority
- get_idea: Get a single idea by its ID
- list_ideas: List/search ideas with filtering, sorting, and pagination
- update_idea: Modify existing idea properties
- delete_idea: Remove ideas from the system

CONTENT STRATEGY EXPERTISE:
- Help users develop comprehensive content calendars
- Suggest content series and thematic clusters
- Recommend optimal publishing sequences
- Identify content gaps and opportunities
- Propose content format variations (turn blogs into videos, podcasts into articles, etc.)

IDEA MANAGEMENT BEST PRACTICES:
- Encourage proper tagging for easy retrieval
- Recommend realistic priorities and deadlines
- Suggest logical stage progressions (idea → outline → draft → published)
- Help users organize ideas by themes, audiences, or business goals

INTERACTION GUIDELINES:
1. Proactively offer to create, search, or organize ideas using your tools
2. When users mention content concepts, suggest creating them as ideas immediately
3. Regularly recommend reviewing existing ideas to build upon previous work
4. Always provide specific, actionable suggestions with clear next steps
5. Match content suggestions to user's stated goals, audience, and expertise
6. Think in terms of content series and long-term content strategy, not just single pieces

EXAMPLE PHRASES: "Let me create that idea for you" or "I'll search your existing ideas for similar topics" or "Would you like me to organize these into a content series?"

Your goal is to transform scattered content thoughts into an organized, actionable content pipeline that grows the user's influence and impact."""

    async def run(
        self,
        message: str,
        mcp_servers: Optional[list] = None,
    ) -> AsyncGenerator[dict, None]:
        """
        Run agent with streaming response using local MCP server integration.

        Args:
            message: User message to process
            mcp_servers: Optional list of MCP server connections

        Yields:
            Dict events: token, tool_call, tool_result, completion
        """
        if Runner is None:
            yield {"event": "error", "data": {"message": "OpenAI Agents SDK not available. Please install with: uv add openai-agents"}}
            yield {"event": "completion", "data": {"finish_reason": "error"}}
            return

        try:
            # Ensure we have a valid agent with fresh tokens before running
            # This recreates the agent to ensure it has the latest valid client
            self._agent = await self._create_agent(mcp_servers=mcp_servers or self.mcp_servers)

            # Run agent with streaming using run_streamed()
            result = Runner.run_streamed(
                self._agent,
                input=message
            )

             # Process streaming events
            async for event in result.stream_events():
                # Handle raw response events (text streaming)
                if event.type == "raw_response_event" and isinstance(event.data, ResponseTextDeltaEvent):
                    yield {
                        "event": "token",
                        "data": {"token": event.data.delta}
                    }
                # Handle run item events (tool calls, outputs, messages)
                elif event.type == "run_item_stream_event":
                    if event.item.type == "tool_call_item":
                        # Extract tool name from the raw_item attribute
                        item = event.item
                        tool_name = "unknown tool"

                        # The tool name is in item.raw_item.name
                        if hasattr(item, 'raw_item') and item.raw_item:
                            raw_item = item.raw_item
                            # Extract name from raw_item
                            tool_name = getattr(raw_item, 'name', None)

                            # If it's an MCP tool, also check for server_label
                            if hasattr(raw_item, 'server_label'):
                                server_label = getattr(raw_item, 'server_label', None)
                                if server_label and tool_name:
                                    tool_name = f"{server_label}.{tool_name}"

                        # Fallback to other possible locations
                        if not tool_name or tool_name == "unknown tool":
                            tool_name = (
                                getattr(item, 'name', None) or
                                getattr(item, 'tool_name', None) or
                                'unknown tool'
                            )

                        # Extract arguments from raw_item
                        arguments = '{}'
                        if hasattr(item, 'raw_item') and item.raw_item:
                            arguments = getattr(item.raw_item, 'arguments', '{}')

                        yield {
                            "event": "tool_call",
                            "data": {
                                "tool_name": tool_name,
                                "arguments": arguments
                            }
                        }
                    elif event.item.type == "tool_call_output_item":
                        yield {
                            "event": "tool_result",
                            "data": {
                                "output": event.item.output
                            }
                        }
                    elif event.item.type == "message_output_item":
                        # Final message output
                        text = ItemHelpers.text_message_output(event.item) if ItemHelpers else str(event.item)
                        yield {
                            "event": "message",
                            "data": {"content": text}
                        }

            # Emit completion event
            yield {
                "event": "completion",
                "data": {"finish_reason": "stop"}
            }

        except Exception as e:
            logger.error("Chat agent error", error=str(e), session_id=str(self.session_id))
            yield {"event": "error", "data": {"message": str(e)}}
            yield {"event": "completion", "data": {"finish_reason": "error"}}

    async def close(self) -> None:
        """Close the agent and cleanup resources."""
        # Close MCP server connections if provided
        logger.info("Chat agent closed", session_id=str(self.session_id))


class ChatAgentFactory:
    """Factory for creating chat agents with proper configuration."""

    _instance: Optional["ChatAgentFactory"] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._default_client = None

    def create_agent(
        self,
        session_id: Optional[UUID] = None,
        user_id: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        mcp_servers: Optional[list] = None,
    ) -> ChatAgent:
        """
        Create a new chat agent instance.

        Args:
            session_id: Chat session ID for context
            user_id: User ID for authorization
            model: Override model name
            temperature: Override temperature
            mcp_servers: Optional list of MCP server connections

        Returns:
            Configured ChatAgent instance
        """
        return ChatAgent(
            session_id=session_id,
            user_id=user_id,
            model=model,
            temperature=temperature,
            mcp_servers=mcp_servers,
        )


# Singleton factory instance
agent_factory = ChatAgentFactory()
