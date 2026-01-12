# Research: MCP-Powered Chatbot Backend

## Executive Summary

This document outlines the research conducted for implementing an MCP-powered chatbot backend for CreatorVault. The research covers the key technologies, architectural patterns, and implementation approaches for delivering streaming chat capabilities, persistent chat history, and MCP server integration for idea management.

## Decision Log

### 1. OpenAI Agent SDK Integration
**Decision**: Use OpenAI Agent SDK as the primary framework for implementing the chatbot functionality.
**Rationale**: The specification explicitly requires OpenAI Agent SDK integration (User Story 1). It provides the necessary infrastructure for streaming responses and tool integration.
**Alternatives considered**:
- LangChain - More complex and vendor-specific
- Custom LLM orchestrator - Higher development overhead
- Anthropic Claude SDK - Doesn't align with specification requirement

### 2. Streaming Response Implementation
**Decision**: Implement Server-Sent Events (SSE) for streaming chat responses.
**Rationale**: The specification requires streaming responses with token-by-token delivery (User Story 1). SSE is the standard approach for real-time server-to-client streaming in web applications.
**Alternatives considered**:
- WebSockets - More complex implementation for unidirectional streaming
- Long polling - Less efficient than SSE
- Chunked Transfer Encoding - Less standardized for this use case

### 3. MCP Server Integration
**Decision**: Implement MCP (Model Context Protocol) server for exposing tools to the AI agent.
**Rationale**: The specification requires MCP server for CRUD operations on ideas (User Story 5). MCP is the emerging standard for connecting AI models to tools and services.
**Alternatives considered**:
- Custom JSON-RPC interface - Would require custom tool integration
- REST-based tools - Less standardized for AI agent integration
- GraphQL-based tools - Overhead for simple tool operations

### 4. Database Schema for Chat History
**Decision**: Use SQLModel for implementing chat session and message models with proper relationships.
**Rationale**: Consistent with existing project architecture that uses SQLModel. Provides proper ORM functionality with Pydantic compatibility.
**Alternatives considered**:
- Raw SQL - Loses benefits of ORM and validation
- SQLAlchemy Core - Less integration with Pydantic schemas
- MongoDB - Doesn't align with existing PostgreSQL-based architecture

### 5. OpenRouter Integration
**Decision**: Integrate with OpenRouter API for flexible model selection.
**Rationale**: The specification requires OpenRouter integration (User Story 2) to provide access to multiple AI models beyond OpenAI.
**Alternatives considered**:
- Direct API integration with individual providers - More maintenance overhead
- Self-hosted model serving - Higher operational complexity
- Single provider approach - Doesn't meet specification requirements

## Technical Deep Dive

### OpenAI Agent SDK Implementation

The OpenAI Agent SDK will be used to create an AI agent that can interact with MCP tools. The agent will handle:

- Natural language processing for user inputs
- Tool selection and invocation based on conversation context
- Response synthesis incorporating tool results
- Streaming response generation with SSE

Key considerations:
- Proper error handling for tool invocations
- Session state management across conversations
- Rate limiting and resource management

### MCP Server Architecture

The MCP server will expose CreatorVault functionality through standardized tool interfaces:

- **add_idea**: Creates new content ideas with title, description, tags
- **list_ideas**: Retrieves existing ideas with filtering capabilities
- **update_idea**: Modifies existing idea properties
- **delete_idea**: Removes ideas from the system
- **expand_idea**: Generates suggestions and related concepts for ideas

The server will be implemented as a FastAPI sub-application mounted at `/api/v1/mcp` as specified in User Story 6.

### Streaming Response Implementation

Using Server-Sent Events (SSE) with the following characteristics:

- Event stream format with proper event types (token, tool_call, completion)
- Proper error handling and reconnection mechanisms
- Token-level response streaming for low latency
- Client-side buffering for optimal display performance

Implementation will leverage FastAPI's streaming response capabilities with proper async/await patterns.

### Database Schema Design

Chat-related models will follow the existing SQLModel patterns:

- **ChatSession**: Stores conversation metadata (user_id, title, created_at, updated_at)
- **ChatMessage**: Stores individual messages (session_id, role, content, timestamp, token_count)
- **MCPToolInvocation**: Tracks tool usage within conversations (session_id, tool_name, parameters, result, duration)

Relationships will follow the existing CreatorVault patterns with proper foreign keys and indexing.

### Authentication and Authorization

The system will leverage existing Better Auth integration:

- JWT token validation for all chat endpoints
- User-specific session isolation
- Rate limiting based on user identity
- Proper authorization checks for accessing chat history

## Risk Assessment

### Technical Risks

1. **MCP Server Compatibility**: Ensuring compatibility with evolving MCP specification
   - Mitigation: Follow official MCP SDK and maintain flexibility for updates

2. **Streaming Performance**: Maintaining low latency for token streaming
   - Mitigation: Proper load testing and performance optimization

3. **Tool Invocation Latency**: Managing response times for external tool calls
   - Mitigation: Implement proper timeouts and caching where appropriate

4. **Memory Management**: Handling long conversations without memory leaks
   - Mitigation: Implement conversation truncation and cleanup mechanisms

### Implementation Risks

1. **Integration Complexity**: Connecting multiple systems (AI agent, MCP, database, auth)
   - Mitigation: Incremental development with clear interfaces

2. **Error Handling**: Managing failures in tool invocations and streaming
   - Mitigation: Comprehensive error handling and graceful degradation

3. **Security**: Protecting against prompt injection and unauthorized access
   - Mitigation: Input validation and proper authorization checks

## Performance Requirements

Based on the specification, the following performance targets must be met:

- Token streaming latency: <200ms between tokens (SC-001)
- First token latency: <2 seconds (SC-001)
- MCP tool completion: 95% within 5 seconds (SC-005)
- Concurrent user support: 100+ users (SC-004)
- Chat history reliability: 99.9% uptime (SC-002)
- Idea CRUD success rate: 95% (SC-003)

## Dependencies and Tools

### Primary Dependencies
- openai (Agent SDK)
- fastapi (Web framework)
- sqlmodel (ORM)
- pydantic (Data validation)
- better-auth (Authentication)
- mcp-sdk (Model Context Protocol)

### Development Tools
- uv (Package management)
- pytest (Testing)
- alembic (Database migrations)
- docker (Containerization)

## Implementation Approach

The implementation will follow a phased approach:

1. **Phase 1**: Core chat endpoint with basic streaming
2. **Phase 2**: Database integration for chat history
3. **Phase 3**: MCP server implementation
4. **Phase 4**: OpenRouter integration
5. **Phase 5**: Advanced features and optimization

Each phase will include proper testing and validation before proceeding to the next.