# Implementation Plan: Chatbot Frontend with OpenAI ChatKit

**Branch**: `002-chatbot-frontend`
**Date**: 2026-01-23
**Branch**: `002-chatbot-frontend`
**Spec**: [spec.md](./spec.md)

## Summary

Implement an AI-powered chatbot frontend using OpenAI ChatKit UI framework, adapted to work with CreatorVault's custom FastAPI backend. The frontend will provide a polished conversational interface with real-time streaming, integrated with the existing ideas management system through ChatKit widgets.

## Technical Context

**Language/Version**: TypeScript 5.x with React 18+
**Framework**: Next.js 16 App Router
**Primary Dependencies**: @openai/chatkit-react, shadcn/ui components, Tailwind CSS
**State Management**: ChatKit built-in state + React Context
**Testing**: Vitest + React Testing Library

## Technology Stack

- **Frontend Framework**: Next.js 16 with App Router
- **Chat UI**: OpenAI ChatKit (@openai/chatkit-react)
- **UI Components**: shadcn/ui with Tailwind CSS
- **Authentication**: Better Auth JWT tokens
- **API Integration**: CustomApiConfig with fetch wrapper
- **Theming**: CSS variables mapped to ChatKit theme

## Constitution Check

✅ **Phase 3 Quality Gates Compliance**
- SDD Compliance: Specification exists and approved
- Privacy-First: JWT authentication for all requests
- AI-Assisted: Uses OpenAI Agents SDK and MCP tools
- Smallest Viable Diff: Extends existing Next.js app
- Observability: Structured logging for all operations
- Technology Stack: Aligned with Phase 3 requirements (Next.js 16, TypeScript, shadcn/ui)
- MCP Tools: Integration with idea management tools
- Response Streaming: SSE consumption for real-time responses

## Implementation Strategy

### Phase 0: Project Setup (Week 1)
- Install @openai/chatkit-react and dependencies
- Set up project structure with proper TypeScript types
- Configure ESLint and Prettier for code quality

### Phase 1: Core Integration (Week 2)
- Create ChatProvider wrapper with CustomApiConfig
- Implement authentication token injection
- Connect to backend streaming endpoints
- Handle theme synchronization

### Phase 2: Feature Completeness (Week 3)
- Build responsive sidebar for session management
- Implement custom widgets for idea tools
- Add markdown rendering for messages
- Optimize performance and error handling

### Phase 3: Polish & Testing (Week 4)
- Add comprehensive unit tests
- Implement integration tests for streaming
- Performance testing for large message history
- Accessibility audit and improvements

## Complex Areas

### Custom API Adapter Pattern
The backend uses a different SSE event format than ChatKit expects. We'll implement a dedicated `/api/v1/chat/chatkit-adapter` endpoint that formats events to match ChatKit's protocol.

### Context Window Optimization
For long conversations, we need intelligent history management. The system will implement a sliding window of last N messages with configurable size based on model token limits.

### Theme Synchronization
ChatKit's theme needs to sync with existing shadcn/ui theme changes. We'll use a React effect to watch for theme changes and update ChatKit configuration dynamically.

## Key Decisions & Rationale

### Choice: OpenAI ChatKit vs Custom UI
**Rationale**: Production-ready framework with built-in streaming, markdown rendering, and tool interactions. Reduces development time significantly and provides better user experience.

### Choice: CustomApiConfig for Backend
**Rationale**: Allows us to keep our custom backend logic (MCP tools, authentication) while using ChatKit's polished UI. The fetch wrapper pattern is clean and testable.

### Choice: Sliding Window Context Management
**Rationale**: Balances token usage with conversation coherence. Implemented via existing repository pattern, easily configurable based on model limits.

## Risk Analysis & Mitigation

| Risk | Impact | Likelihood | Mitigation |
|------|--------|-----------|-----------|
| ChatKit incompatible with backend SSE | High | Medium | Implement dedicated adapter endpoint |
| Theme sync performance issues | Medium | Low | Use React Context for efficient updates |
| JWT token refresh complications | High | Low | Integrate with Better Auth's session management |
| Context window too large/small | Medium | Medium | Make window size configurable via env vars |

## Non-Functional Requirements

### Performance
- **First Token Latency**: <200ms (SC-001)
- **Streaming Rate**: <100ms between tokens
- **History Load**: <500ms for 50-message session
- **Responsive Design**: Works on mobile (<768px) and desktop

### Security
- All requests include valid JWT token (FR-003, SC-003)
- Token refresh handled gracefully
- No data leakage to external APIs
- Secure storage of auth tokens (httpOnly cookies)

### Reliability
- 100% state sync after reload (SC-005)
- Graceful degradation on network errors
- Optimistic UI for message sending
- Automatic reconnection on SSE disconnect

### Observability
- Structured logging for all chat operations
- Metrics for API calls, error rates, latency
- User action tracking (messages sent, tools used)
- Error boundaries with fallback UI

## Generated Artifacts

This plan will produce the following deliverables:

1. **research.md** - Technical decisions and alternatives
2. **data-model.md** - Frontend data entities and relationships
3. **contracts/openapi.yaml** - API specifications for frontend-backend communication
4. **quickstart.md** - Developer guide for setup and testing
5. **Implementation code** - Complete frontend implementation following the plan

## Next Steps

1. Review and approve this plan
2. Proceed to `/sp.tasks` for detailed implementation tasks
3. Begin implementation using defined phases
4. Validate against success criteria at each milestone