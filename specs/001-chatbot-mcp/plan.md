# Implementation Plan: MCP-Powered Chatbot Backend

**Branch**: `001-chatbot-mcp` | **Date**: 2026-01-12 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/001-chatbot-mcp/spec.md`

**Note**: This template is filled in by the `/sp.plan` command. See `.specify/templates/commands/plan.md` for the execution workflow.

## Summary

Implement an MCP-powered chatbot backend that provides streaming chat capabilities using OpenAI Agent SDK, persistent chat history with proper schema/models, and MCP server integration for CRUD operations on content ideas. The system will support OpenRouter integration for flexible model selection and will be mounted as a sub-application within the existing FastAPI application.

## Technical Context

<!--
  ACTION REQUIRED: Replace the content in this section with the technical details
  for the project. The structure here is presented in advisory capacity to guide
  the iteration process.
-->

**Language/Version**: Python 3.13+ (managed by `uv` package manager)
**Primary Dependencies**: FastAPI 0.115+, SQLModel 0.0.22+, Pydantic v2, OpenAI Agent SDK, MCP Server SDK, OpenRouter API
**Storage**: Neon Serverless PostgreSQL with connection pooling via PgBouncer
**Testing**: pytest with pytest-asyncio for async tests
**Target Platform**: Linux server (containerized with Docker)
**Project Type**: Web application (backend API service)
**Performance Goals**: <200ms token streaming latency, 95% of MCP tool invocations complete within 5 seconds, handle 100+ concurrent chat sessions
**Constraints**: 32KB content size limit per message, 30-second timeout on MCP tool invocations, 10 requests per minute rate limit per user, 20 base connections + 10 overflow for PostgreSQL
**Scale/Scope**: Support 100+ concurrent users, 99.9% uptime for chat history, 95% success rate for idea CRUD operations via AI

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### Phase 3 Quality Gates Compliance
✅ **SDD Compliance**: Feature specification exists and follows spec-first approach
✅ **Privacy-First**: Chat history will be encrypted and protected with authentication
✅ **AI-Assisted, Human-Centric**: AI agents will assist but human maintains control
✅ **Smallest Viable Diff**: Implementation will follow minimal change principle
✅ **Observability**: All operations will be traceable with structured logs
✅ **Technology Stack Alignment**: Using FastAPI, SQLModel, Pydantic v2 as required
✅ **MCP Tools**: Will implement required tools: add_idea, list_ideas, expand_idea, update_idea, delete_idea
✅ **Response Streaming**: Will implement Server-Sent Events (SSE) for real-time responses

## Project Structure

### Documentation (this feature)

```text
specs/[###-feature]/
├── plan.md              # This file (/sp.plan command output)
├── research.md          # Phase 0 output (/sp.plan command)
├── data-model.md        # Phase 1 output (/sp.plan command)
├── quickstart.md        # Phase 1 output (/sp.plan command)
├── contracts/           # Phase 1 output (/sp.plan command)
└── tasks.md             # Phase 2 output (/sp.tasks command - NOT created by /sp.plan)
```

### Source Code (repository root)

```text
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                # Application factory and routing
│   ├── api/
│   │   ├── __init__.py
│   │   ├── deps.py           # Dependency injection
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── api.py        # API router
│   │       └── endpoints/    # Individual endpoints
│   │           ├── auth.py
│   │           ├── ideas.py
│   │           ├── users.py
│   │           └── chat.py   # New: Chatbot endpoints
│   ├── models/               # SQLModel database models
│   │   ├── __init__.py
│   │   ├── base.py           # Base model
│   │   ├── user.py           # User model
│   │   ├── idea.py           # Idea model
│   │   └── chat.py           # New: Chat session/message models
│   ├── schemas/              # Pydantic schemas
│   │   ├── __init__.py
│   │   ├── user.py           # User schemas
│   │   ├── idea.py           # Idea schemas
│   │   ├── auth.py           # Auth schemas
│   │   └── chat.py           # New: Chat schemas
│   ├── services/             # Business logic
│   │   ├── __init__.py
│   │   ├── auth.py           # Authentication logic
│   │   ├── ideas.py          # Idea management logic
│   │   └── chat.py           # New: Chat services
│   ├── core/                 # Core configuration
│   │   ├── __init__.py
│   │   ├── config.py         # Configuration settings
│   │   ├── security.py       # Security utilities
│   │   └── database.py       # Database utilities
│   └── agents/               # New: AI agent implementations
│       ├── __init__.py
│       ├── chat_agent.py     # OpenAI Agent SDK implementation
│       ├── mcp_server.py     # MCP server implementation
│       └── tools/            # MCP tools for idea management
│           ├── __init__.py
│           ├── idea_tools.py # Tools for CRUD operations on ideas
│           └── chat_tools.py # Tools for chat session management
├── alembic/                  # Database migrations
│   └── versions/             # Migration files
├── tests/
│   ├── __init__.py
│   ├── conftest.py          # Test configuration
│   ├── test_auth.py         # Authentication tests
│   ├── test_ideas.py        # Idea management tests
│   ├── test_chat.py         # New: Chat tests
│   └── test_agents/         # New: Agent tests
│       ├── __init__.py
│       ├── test_chat_agent.py
│       └── test_mcp_tools.py
├── requirements.txt          # Production dependencies
├── requirements-dev.txt      # Development dependencies
└── alembic.ini              # Migration configuration
```

**Structure Decision**: Extending existing backend structure with new chat and agent modules to implement MCP-powered chatbot functionality while maintaining consistency with existing architecture patterns.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| [e.g., 4th project] | [current need] | [why 3 projects insufficient] |
| [e.g., Repository pattern] | [specific problem] | [why direct DB access insufficient] |
