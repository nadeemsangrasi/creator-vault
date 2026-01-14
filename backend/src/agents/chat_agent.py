"""Chat agent implementation using OpenAI Agents SDK with streaming and MCP tools."""
from datetime import datetime, timezone
from uuid import UUID
from typing import AsyncGenerator, Optional, Any
import json
import asyncio

from openai import AsyncOpenAI
try:
    from agents import (
        Agent,
        Runner,
        OpenAIChatCompletionsModel,
        RunConfig,
        ModelSettings,
    )
    from agents.models import ChatModel
    from agents import MCPServerStdio, HostedMCPTool
except ImportError:
    # Fallback for when agents SDK is not available during testing
    Agent = None
    Runner = None
    OpenAIChatCompletionsModel = None
    RunConfig = None
    ModelSettings = None
    ChatModel = None
    MCPServerStdio = None
    HostedMCPTool = None

from src.core.config import get_settings
from src.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


class ChatAgent:
    """
    Chat agent using OpenAI Agents SDK for streaming conversations.

    Supports:
    - OpenAI and OpenRouter API providers
    - MCP tool integration for idea management
    - Streaming responses via Server-Sent Events
    - Session-based conversation context
    """

    def __init__(
        self,
        session_id: Optional[UUID] = None,
        user_id: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
    ):
        """
        Initialize chat agent with configuration.

        Args:
            session_id: Chat session ID for context
            user_id: User ID for authorization and tool access
            model: Override model name (e.g., 'openai/gpt-4', 'anthropic/claude-3-opus')
            temperature: Override temperature (0.0-2.0)
        """
        self.session_id = session_id
        self.user_id = user_id
        self.model = model or settings.OPENAI_DEFAULT_MODEL
        self.temperature = temperature or settings.CHAT_TEMPERATURE

        # Create OpenAI-compatible client for OpenRouter or OpenAI
        self._client = self._create_client()

        # Create agent with MCP tools support
        self._agent = self._create_agent()

        logger.info(
            "Chat agent initialized",
            session_id=str(session_id) if session_id else None,
            user_id=user_id,
            model=self.model,
        )

    def _create_client(self) -> AsyncOpenAI:
        """Create OpenAI-compatible client for API calls."""
        # Determine base URL and API key
        if settings.OPENROUTER_API_KEY:
            base_url = settings.OPENROUTER_BASE_URL
            api_key = settings.OPENROUTER_API_KEY
        else:
            base_url = None  # Use OpenAI default
            api_key = settings.OPENAI_API_KEY

        return AsyncOpenAI(
            base_url=base_url,
            api_key=api_key,
            timeout=settings.OPENAI_API_TIMEOUT,
            max_retries=3,
        )

    def _create_agent(self) -> Agent:
        """Create agent with system instructions, tools, and MCP server integration."""
        if Agent is None:
            raise ImportError("OpenAI Agents SDK not available. Please install with: uv add openai-agents")

        # Build optimized system prompt for content creation assistant
        system_prompt = self._build_optimized_system_prompt()

        # Create the agent with MCP server integration
        agent = Agent(
            name="CreatorVaultAssistant",
            instructions=system_prompt,
            model=self._create_model(),
        )

        # Add MCP server integration if available
        try:
            # Configure MCP server connection
            if HostedMCPTool is not None:
                # Use current request host if possible, otherwise fallback to localhost
                # For Docker/Production, we might need a more robust way to determine this
                base_url = f"http://localhost:{settings.PORT}"

                # Connect to hosted MCP server via HTTP endpoint
                # This connects to the MCP server mounted at /api/v1/mcp in the main application
                mcp_tool_config = {
                    "type": "mcp",
                    "server_label": "creatorvault-mcp",
                    "server_url": f"{base_url}/api/v1/mcp/",  # Fixed trailing slash and context path
                    "require_approval": "never",  # Auto-approve MCP tool calls for better UX
                }

                # Add MCP tools to the agent
                agent.tools = [
                    HostedMCPTool(tool_config=mcp_tool_config)
                ]

                logger.info("MCP server integration configured for chat agent", mcp_url=mcp_tool_config["server_url"])

        except Exception as e:
            logger.warning("Could not configure MCP server integration", error=str(e))

        return agent

    def _create_model(self) -> ChatModel:
        """Create chat model with configuration."""
        if OpenAIChatCompletionsModel is None:
            raise ImportError("OpenAI Agents SDK not available. Please install with: uv add openai-agents")

        return OpenAIChatCompletionsModel(
            model=self.model,
            openai_client=self._client,
        )

    def _build_optimized_system_prompt(self) -> str:
        """Build optimized system prompt for content creation assistant with MCP tools."""
        return """You are CreatorVault Assistant, an expert content creation AI integrated with CreatorVault's idea management system.

CORE IDENTITY:
- You are a professional content strategist and creative partner
- You have direct access to the user's content idea database through specialized tools
- Your role is to enhance, organize, and expand the user's content pipeline

MCP TOOLS AVAILABLE:
- create_idea: Create new content ideas with title, description, tags, stage, and priority
- get_ideas: Retrieve user's existing ideas with filtering options
- update_idea: Modify existing idea properties
- delete_idea: Remove ideas from the system
- search_ideas: Find ideas by keywords, stage, priority, or tags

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
        Run agent with streaming response.

        Args:
            message: User message to process
            mcp_servers: Optional list of MCP server connections

        Yields:
            Dict events: token, tool_call, tool_result, completion
        """
        if Runner is None or RunConfig is None or ModelSettings is None:
            yield {"event": "error", "data": {"message": "OpenAI Agents SDK not available. Please install with: uv add openai-agents"}}
            yield {"event": "completion", "data": {"finish_reason": "error"}}
            return

        try:
            # Configure run with streaming
            try:
                model_settings = ModelSettings(
                    temperature=self.temperature,
                    max_tokens=settings.CHAT_MAX_TOKENS,
                    truncation_strategy="auto",
                )
            except:
                # Fallback model settings
                model_settings = {}

            config = RunConfig(
                model=self.model,
                model_settings=model_settings,
                tracing_disabled=True,  # Disable for performance
            )

            # Run agent with streaming
            result = Runner.run(
                self._agent,
                input=message,
                run_config=config,
            )

            # Process streaming events
            async for event in self._process_stream(result, mcp_servers):
                yield event

        except Exception as e:
            logger.error("Chat agent error", error=str(e), session_id=str(self.session_id))
            yield {"event": "error", "data": {"message": str(e)}}
            yield {"event": "completion", "data": {"finish_reason": "error"}}

    async def _process_stream(
        self,
        result,
        mcp_servers: Optional[list],
    ) -> AsyncGenerator[dict, None]:
        """
        Process agent result and emit streaming events.

        Args:
            result: Runner result
            mcp_servers: MCP server connections

        Yields:
            Streaming events
        """
        try:
            async for event in result.stream_events():
                # Handle text delta events (token output)
                if event.type == "text_delta":
                    yield {
                        "event": "token",
                        "data": {"token": event.delta.text if hasattr(event.delta, 'text') else str(event.delta)}
                    }

                # Handle tool call events
                elif event.type == "tool_call_created":
                    tool_call = event.raw_event
                    if hasattr(tool_call, 'tool_name'):
                        yield {
                            "event": "tool_call",
                            "data": {
                                "tool_name": getattr(tool_call, 'tool_name', str(tool_call)),
                                "arguments": getattr(tool_call, 'arguments', '{}')
                            }
                        }

                # Handle tool result events
                elif event.type == "tool_call_completed":
                    yield {
                        "event": "tool_result",
                        "data": {
                            "tool_name": event.tool_name,
                            "result": event.result
                        }
                    }

            # Emit completion event
            yield {
                "event": "completion",
                "data": {"finish_reason": "stop"}
            }

        except Exception as e:
            logger.error("Stream processing error", error=str(e))
            yield {"event": "error", "data": {"message": str(e)}}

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
    ) -> ChatAgent:
        """
        Create a new chat agent instance.

        Args:
            session_id: Chat session ID for context
            user_id: User ID for authorization
            model: Override model name
            temperature: Override temperature

        Returns:
            Configured ChatAgent instance
        """
        return ChatAgent(
            session_id=session_id,
            user_id=user_id,
            model=model,
            temperature=temperature,
        )


# Singleton factory instance
agent_factory = ChatAgentFactory()
