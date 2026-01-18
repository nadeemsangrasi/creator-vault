# Implementation Tasks: MCP-Powered Chatbot Backend

**Feature**: MCP-Powered Chatbot Backend | **Date**: 2026-01-12 | **Branch**: `001-chatbot-mcp`

**Overview**: Implementation tasks for building an MCP-powered chatbot backend that provides streaming chat capabilities using OpenAI Agent SDK, persistent chat history with proper schema/models, and MCP server integration for CRUD operations on content ideas.

## Dependencies

- User Story 3 (Persistent Chat History) must be partially complete before User Story 1 can be fully tested
- User Story 5 (MCP Server) needs to be functional before User Story 1 can utilize tools
- User Story 6 (MCP Server Mounting) should be done after User Story 5 is implemented

## Parallel Execution Opportunities

- User Story 2 (OpenRouter Integration) can be developed in parallel with User Story 1 (Streaming Chat)
- User Story 3 (Chat History) and User Story 4 (Session Management) can be developed together
- User Story 7 (Configuration) can be developed in parallel with other user stories

## Implementation Strategy

1. **MVP Scope**: Focus on User Story 1 (Streaming Chat) and User Story 5 (MCP Tools) for initial working demo
2. **Incremental Delivery**: Add persistence (User Story 3) and session management (User Story 4) next
3. **Enhancements**: Add OpenRouter integration (User Story 2) and advanced configuration (User Story 7)

---

## Phase 1: Setup Tasks

### Project Initialization
- [x] T001 Set up backend project structure with required dependencies (Python 3.13+, FastAPI 0.115+, SQLModel 0.0.22+, Pydantic v2)
- [x] T002 [P] Install OpenAI Agent SDK and MCP Server SDK dependencies
- [x] T003 [P] Install OpenRouter API client dependencies
- [x] T004 Configure project environment variables for API keys and configuration
- [x] T005 [P] Set up database connection pooling with 20 base connections and 10 overflow (FR-018)

---

## Phase 2: Foundational Tasks

### Authentication Integration
- [x] T006 Implement JWT token validation middleware for chat endpoints (FR-002)
- [x] T007 [P] Implement user authorization checks for chat data access (FR-005)
- [x] T008 [P] Implement rate limiting middleware (10 requests per minute per user) (FR-017)

### Input Validation
- [x] T009 Implement content size validation (32KB limit) for chat messages (FR-015)
- [x] T010 [P] Implement input sanitization to prevent injection attacks (FR-009)

---

## Phase 3: User Story 1 - Streamable Chat Endpoint with OpenAI Agent SDK (Priority: P1)

**Goal**: Enable real-time conversations with an AI assistant that streams responses token-by-token.

**Independent Test**: Send a message to the chat endpoint and verify that responses are received as a stream of tokens/events.

### Models
- [x] T011 [US1] Create ChatMessage model with role, content, timestamps, and session association (per data-model.md)
- [x] T012 [P] [US1] Create ChatSession model with user_id, title, description, and timestamps (per data-model.md)

### Services
- [x] T013 [US1] Implement ChatService for managing chat sessions and messages
- [x] T014 [P] [US1] Implement token counting functionality for messages

### Agent Implementation
- [x] T015 [US1] Create OpenAI Agent SDK integration using `/openai-agent-sdk` skill
- [x] T016 [P] [US1] Implement streaming response handler with Server-Sent Events (FR-001)
- [x] T017 [US1] Implement connection recovery mechanism for network interruptions (FR-008)
- [x] T018 [P] [US1] Implement 200ms token streaming latency requirement (SC-001)

### Endpoints
- [x] T019 [US1] Create streaming chat endpoint at `/api/v1/chat/stream`
- [x] T020 [P] [US1] Implement authentication for chat endpoint (FR-002)

### Integration
- [x] T021 [US1] Connect streaming chat endpoint to OpenAI Agent
- [x] T022 [P] [US1] Test streaming response with token-by-token delivery

---

## Phase 4: User Story 2 - Custom Model Configuration with OpenRouter Integration (Priority: P2)

**Goal**: Allow users to configure and use different AI models through OpenRouter integration.

**Independent Test**: Configure different models via OpenRouter and verify that chat conversations use the selected model.

### OpenRouter Integration
- [x] T023 [US2] Implement OpenRouter API client using `/openai-agent-sdk` skill
- [x] T024 [P] [US2] Create model selection configuration in ChatService
- [x] T025 [US2] Implement model switching functionality (FR-011)

### Endpoints
- [x] T026 [US2] Create model configuration endpoint for selecting models
- [x] T027 [P] [US2] Update chat endpoint to accept model parameter

---

## Phase 5: User Story 3 - Persistent Chat History Schema and Models (Priority: P2)

**Goal**: Save chat conversations persistently in the database with proper schema and models.

**Independent Test**: Create chat sessions and messages, store them in the database, and retrieve them.

### Models
- [x] T028 [US3] Create ChatMessage model with all required fields per data-model.md (complete implementation)
- [x] T029 [P] [US3] Create ChatSession model with all required fields per data-model.md (complete implementation)
- [x] T030 [US3] Create MCPToolInvocation model with all required fields per data-model.md (per data-model.md)

### Database Migrations
- [x] T031 [US3] Generate Alembic migration for ChatSession table
- [x] T032 [P] [US3] Generate Alembic migration for ChatMessage table
- [x] T033 [US3] Generate Alembic migration for MCPToolInvocation table
- [x] T034 [P] [US3] Apply database migrations to create tables

**Migration Applied**: Revision 002 - Successfully added chat tables without affecting existing schema

### Services
- [x] T035 [US3] Implement ChatService methods for creating chat sessions (FR-003)
- [x] T036 [P] [US3] Implement ChatService methods for saving chat messages (FR-004)
- [x] T037 [US3] Implement ChatService methods for retrieving chat history

### Endpoints
- [x] T038 [US3] Create endpoint for creating chat sessions
- [x] T039 [P] [US3] Create endpoint for retrieving chat messages by session

---

## Phase 6: User Story 4 - Session Management and Thread Organization (Priority: P2)

**Goal**: Organize chat conversations into sessions/threads for better productivity.

**Independent Test**: Create, list, and manage chat sessions.

### Services
- [x] T040 [US4] Extend ChatService with session management functionality
- [x] T041 [P] [US4] Implement session listing with proper user authorization (FR-005)

### Endpoints
- [x] T042 [US4] Create endpoint for listing user's chat sessions
- [x] T043 [P] [US4] Create endpoint for deleting chat sessions
- [x] T044 [US4] Create endpoint for updating session metadata

---

## Phase 7: User Story 5 - MCP Server for Chatbot CRUD Ideas Operations (Priority: P1)

**Goal**: Enable AI chatbot to interact with content ideas through MCP tools for CRUD operations.

**Independent Test**: Invoke MCP tools from the chatbot that interact with ideas.

### MCP Server Implementation
- [x] T045 [US5] Create MCP server structure using `/mcp-server-builder` skill
- [x] T046 [P] [US5] Implement health check endpoint for MCP server
- [x] T047 [US5] Implement tool discovery endpoint (FR-010)

### MCP Tools for Ideas
- [x] T048 [US5] Create `create_idea` MCP tool using `/tool-design` skill
- [x] T049 [P] [US5] Create `get_ideas` MCP tool using `/tool-design` skill
- [x] T050 [US5] Create `update_idea` MCP tool using `/tool-design` skill
- [x] T051 [P] [US5] Create `delete_idea` MCP tool using `/tool-design` skill
- [x] T052 [US5] Create `search_ideas` MCP tool using `/tool-design` skill

### Integration
- [x] T053 [US5] Connect MCP tools to existing Idea models and services
- [x] T054 [P] [US5] Test MCP tools for idea CRUD operations (FR-007)

**Schema Consistency Check**: MCP CRUD operations now properly map to API CRUD operations - tags field handled correctly as list in schemas and comma-separated string in database

**Additional Fixes Applied**:
- Added missing `priority` parameter to `search_ideas` MCP tool
- Added missing `offset` parameter to `search_ideas` MCP tool for pagination consistency
- Fixed all parameter mappings between MCP tools and service layer

---

## Phase 8: User Story 6 - MCP Server Mounting in FastAPI (Priority: P2)

**Goal**: Mount MCP server within FastAPI application as sub-application at `/api/v1/mcp`.

**Independent Test**: Verify MCP endpoints are accessible through main application.

### Mounting Implementation
- [x] T055 [US6] Mount MCP server as FastAPI sub-application using `/mcp-server-builder` skill
- [x] T056 [P] [US6] Configure MCP endpoints at `/api/v1/mcp/*` path
- [x] T057 [US6] Implement shared authentication context between main API and MCP server

### Testing
- [x] T058 [US6] Test MCP endpoints accessibility at `/api/v1/mcp/*` (FR-014)
- [x] T059 [P] [US6] Verify authentication sharing between main API and MCP server

---

## Phase 9: User Story 7 - MCP Server Configuration and Optimized System Prompt (Priority: P2)

**Goal**: Configure chatbot with MCP server integration and optimized system prompt for content creation.

**Independent Test**: Verify AI behaves appropriately with enhanced knowledge of tools and context.

### System Prompt Configuration
- [x] T060 [US7] Create optimized system prompt for content creation using `/openai-agent-sdk` skill
- [x] T061 [P] [US7] Implement system prompt configuration in ChatAgent
- [x] T062 [US7] Configure MCP server integration in OpenAI Agent (FR-012, FR-013)

### Testing
- [x] T063 [US7] Test AI behavior with optimized system prompt
- [x] T064 [P] [US7] Verify AI utilization of MCP tools effectively

**Implementation Details**:
- Optimized system prompt created with detailed content strategy guidelines and MCP tool usage instructions
- MCP server integration configured using HostedMCPTool to connect to the CreatorVault MCP server
- Agent configured to use the MCP tools available at the /api/v1/mcp endpoint
- Proper error handling for when OpenAI Agents SDK is not available

---

## Phase 10: User Story 8 - MCP Tool Discovery and Registration (Priority: P3)

**Goal**: Dynamically discover and register MCP tools for chatbot extensibility.

**Independent Test**: Register new MCP tools and verify they appear in tool discovery endpoint.

### Dynamic Registration
- [x] T065 [US8] Implement dynamic MCP tool registration system
- [x] T066 [P] [US8] Create tool registry with schema validation
- [x] T067 [US8] Update tool discovery endpoint to use dynamic registry

### Testing
- [x] T068 [US8] Test dynamic tool registration functionality
- [x] T069 [P] [US8] Verify new tools appear in discovery endpoint (FR-010)

---

## Phase 11: Tool Invocation and Timeout Handling

### MCP Tool Invocation
- [x] T070 Implement MCP tool invocation tracking with MCPToolInvocation model (per data-model.md)
- [x] T071 [P] Implement 30-second timeout for MCP tool invocations (FR-016)
- [x] T072 Implement error handling for failed MCP tool invocations
- [x] T073 [P] Implement status tracking for tool invocation lifecycle (per data-model.md)

### Integration with Chat Streaming
- [x] T074 Connect MCP tool invocation to streaming chat endpoint
- [x] T075 [P] Handle tool results incorporation into streaming response (acceptance scenario US1.3)

---

## Phase 12: Performance and Reliability

### Performance Optimization
- [x] T076 Implement connection pooling optimization for 100+ concurrent users (SC-004)
- [x] T077 [P] Optimize database queries for chat history retrieval
- [x] T078 Implement caching for frequently accessed data

### Reliability
- [x] T079 Implement retry logic for failed MCP tool invocations
- [x] T080 [P] Implement graceful degradation when database is unavailable
- [x] T081 Add monitoring and alerting for chat service performance

---

## Phase 13: Testing and Validation

### Unit Tests
- [x] T082 Create unit tests for ChatService using pytest
- [x] T083 [P] Create unit tests for MCP tools using pytest
- [x] T084 Create unit tests for authentication middleware

### Integration Tests
- [x] T085 Create integration tests for streaming chat endpoint
- [x] T086 [P] Create integration tests for MCP tool invocation
- [x] T087 Create integration tests for chat history persistence

### Performance Tests
- [x] T088 Implement performance tests for token streaming latency (SC-001)
- [x] T089 [P] Implement performance tests for MCP tool execution time (SC-005)
- [x] T090 Create load tests for concurrent user handling (SC-004)

---

## Phase 14: Polish & Cross-Cutting Concerns

### Error Handling
- [x] T091 Implement comprehensive error handling for edge cases (edge cases from spec)
- [x] T092 Add structured logging for observability (per constitution)
- [x] T093 Implement user-friendly error messages

### Documentation
- [x] T094 Update API documentation with new endpoints
- [x] T095 [P] Create developer documentation for MCP tool creation
- [x] T096 Add usage examples to quickstart guide

### Security
- [x] T097 Implement input validation for all endpoints (FR-009)
- [x] T098 [P] Add rate limiting to prevent abuse (FR-017)
- [x] T099 Perform security review of MCP tool integration