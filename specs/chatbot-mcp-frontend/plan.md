# Implementation Plan: Chatbot Frontend Architecture

**Branch**: `001-chatbot-frontend-architecture` | **Date**: 2026-01-23 | **Spec**: [link]
**Input**: Feature specification from `/specs/001-chatbot-frontend-architecture/spec.md`

**Note**: This template is filled in by the `/sp.plan` command. See `.specify/templates/commands/plan.md` for the execution workflow.

## Summary

Implementation of a comprehensive chatbot frontend architecture for CreatorVault with seven core user stories:
1. Modern chat interface with sidebar for history management and input area (P1)
2. Real-time message streaming from AI agent (P1)
3. Comprehensive chat history management (P1)
4. Floating chatbot widget for instant access on all pages (P2)
5. AI agent tool call visibility with clear visual indicators (P2)
6. Modern AI tools UI experience with well-designed components (P2)
7. Theme consistency matching existing CreatorVault design (P3)

Technical approach leverages Next.js 16 with App Router, TypeScript with strict mode, Tailwind CSS 4.x with shadcn/ui components, and Framer Motion for animations. Authentication uses existing Better Auth JWT tokens with automatic refresh. The floating widget maintains user context across all application pages while ensuring seamless integration with the CreatorVault theme system.

## Phase 1 Deliverables
- ✅ research.md: Technical research and decision documentation
- ✅ data-model.md: Complete data model for chat entities
- ✅ contracts/: API contracts (chat-api.yaml)
- ✅ quickstart.md: Implementation guide for developers

## Technical Context

<!--
  ACTION REQUIRED: Replace the content in this section with the technical details
  for the project. The structure here is presented in advisory capacity to guide
  the iteration process.
-->

**Language/Version**: TypeScript 5.0+ (strict mode), Next.js 16 (App Router)
**Primary Dependencies**: React 18, Tailwind CSS 4.x, shadcn/ui, Framer Motion, Better Auth, OpenAI Agent SDK
**Storage**: Browser storage for temporary state, PostgreSQL via backend API for persistent data
**Testing**: Vitest + React Testing Library, Playwright for E2E tests
**Target Platform**: Web browsers (Chrome 90+, Safari 15+, Firefox 90+)
**Project Type**: Web application (frontend extension to existing CreatorVault)
**Performance Goals**: <200ms token streaming delay, <300ms session switching, 60fps animations
**Constraints**: Must integrate with existing CreatorVault theming, use Better Auth JWT tokens, follow WCAG AA accessibility
**Scale/Scope**: Up to 100 concurrent chat sessions per user, unlimited messages per session, real-time streaming responses

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### Phase 3 Quality Gates Compliance
- ✅ Working OpenAI ChatKit UI with conversational interface (adapted to custom backend)
- ✅ OpenAI Agents SDK integration for natural language processing
- ✅ MCP server with tools for idea management operations
- ✅ Stateless chat endpoint with database-persisted conversation history
- ✅ AI-powered brainstorming capabilities (idea expansion, angle suggestions)
- ✅ Natural language commands working (add, list, update, delete, expand ideas)
- ✅ Complete PHR trail documenting AI integration and architectural decisions

### Frontend-Specific Compliance
- ✅ Uses Next.js 16 with App Router (per constitution)
- ✅ TypeScript with strict mode enabled (per constitution)
- ✅ Tailwind CSS 4.x with shadcn/ui components (per constitution)
- ✅ Framer Motion for animations (per constitution)
- ✅ Better Auth integration for authentication (per constitution)
- ✅ Observability and debuggability implemented (per constitution)
- ✅ Privacy-first approach maintained (per constitution)
- ✅ Smallest viable diff principle followed (per constitution)

### Post-Design Constitution Check
- ✅ Data model aligns with privacy-first principle
- ✅ API contracts support observability requirements
- ✅ Architecture enables stateless chat endpoints
- ✅ Authentication approach maintains security standards
- ✅ Performance goals achievable within technical constraints
- ✅ Error handling strategy supports debuggability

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
<!--
  ACTION REQUIRED: Replace the placeholder tree below with the concrete layout
  for this feature. Delete unused options and expand the chosen structure with
  real paths (e.g., apps/admin, packages/something). The delivered plan must
  not include Option labels.
-->

```text
# Option 2: Web application (existing structure)
frontend/
├── src/
│   ├── app/
│   │   ├── chat/                 # Main chat interface with sidebar
│   │   │   ├── page.tsx         # Chat interface with sidebar and history
│   │   │   ├── layout.tsx       # Chat layout
│   │   │   └── components/      # Chat-specific components
│   │   ├── floating-chat/       # Floating chat widget
│   │   │   ├── page.tsx         # Floating chat implementation
│   │   │   └── components/      # Floating widget components
│   │   └── globals.css          # Global styles and theme variables
│   ├── components/
│   │   ├── ui/                  # shadcn/ui components
│   │   ├── chat/                # Chat-specific UI components
│   │   │   ├── chat-interface.tsx
│   │   │   ├── message-display.tsx
│   │   │   ├── input-composer.tsx
│   │   │   ├── session-sidebar.tsx
│   │   │   ├── floating-chat-widget.tsx
│   │   │   └── mcp-tool-indicator.tsx
│   │   └── theme/               # Theme-related components
│   ├── lib/
│   │   ├── utils.ts             # Utility functions
│   │   ├── auth.ts              # Authentication utilities
│   │   └── api/                 # API client utilities
│   ├── hooks/
│   │   ├── use-chat-streaming.ts # Chat streaming hook
│   │   └── use-floating-chat.ts  # Floating widget hook
│   └── store/
│       └── chat-store.ts        # Zustand store for chat state
├── public/
│   └── [static assets]
└── types/
    └── chat.d.ts                # Chat-related TypeScript definitions

backend/  # Existing backend for API
├── src/
│   ├── api/
│   │   └── v1/
│   │       ├── endpoints/
│   │       │   └── chat.py     # Chat API endpoints
│   │       └── models/          # Chat API models
│   │           └── chat.py     # Chat request/response models
│   ├── services/
│   │   └── chat_service.py     # Chat business logic
│   ├── repositories/
│   │   └── chat_repository.py  # Chat data access layer
│   ├── models/
│   │   └── chat.py             # Chat database models
│   └── agents/
│       └── chat_agent.py       # AI agent integration
└── tests/
    └── [chat-related tests]

shared/  # Shared types between frontend and backend
└── types/
    └── chat.ts                 # Shared chat types
```

**Structure Decision**: Extending the existing web application structure to add chat functionality. The frontend will be enhanced with chat-specific pages and components while maintaining integration with the existing backend API. The floating chat widget will be implemented as a persistent component available across all pages.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| [e.g., 4th project] | [current need] | [why 3 projects insufficient] |
| [e.g., Repository pattern] | [specific problem] | [why direct DB access insufficient] |
