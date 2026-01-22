# Implementation Tasks: Chatbot Frontend with OpenAI ChatKit

**Feature**: Chatbot Frontend with OpenAI ChatKit
**Branch**: `002-chatbot-frontend`
**Date**: 2026-01-23

## Overview

Tasks for building an AI-powered chatbot frontend using OpenAI ChatKit UI framework, integrated with CreatorVault's custom FastAPI backend.

---

## Implementation Strategy

**MVP Scope**: Focus on User Story 1 (Chat Interface) and User Story 2 (Custom Backend Adaptation) for initial working demo.

**Parallel Execution**: User Story 3 (Theming) and User Story 4 (Widgets) can be developed in parallel after foundational tasks complete.

**Incremental Delivery**:
1. Phase 1: Project setup and infrastructure
2. Phase 2: Core ChatKit integration with backend
3. Phase 3: Theming and UI polish
4. Phase 4: Custom widgets for idea management
5. Phase 5: Advanced features and optimizations

---

## Phase 1: Project Setup & Infrastructure

**Goal**: Install dependencies and configure project structure.

Parallel Execution: All tasks in this phase can run in parallel as they touch different files.

- [ ] T001 [P] Install @openai/chatkit-react using npm in frontend/package.json
- [ ] T002 [P] Install @types for ChatKit using npm in frontend/package.json
- [ ] T003 [P] Configure TypeScript types for ChatKit in frontend/src/types/chatkit.d.ts
- [ ] T004 [P] Set up project structure: mkdir -p frontend/src/app/(protected)/chat/components/
- [ ] T005 [P] Set up project structure: mkdir -p frontend/src/lib/api/
- [ ] T006 [P] Set up project structure: mkdir -p frontend/src/hooks/
- [ ] T007 [P] Configure ESLint to allow ChatKit imports in frontend/.eslintrc.json
- [ ] T008 [P] Configure Tailwind CSS to include ChatKit styles in frontend/tailwind.config.ts

---

## Phase 2: Foundational - Core ChatKit Integration

**Goal**: Set up authentication, API client, and basic ChatProvider.

### Skills Required: `/chatkit-custom-backend`, `/better-auth-nextjs`

- [ ] T009 [P] Create frontend/src/lib/auth.ts with useAuth hook for JWT token access
- [ ] T010 [P] Create frontend/src/lib/api/chat-client.ts with ChatKit SSE adapter
- [ ] T011 Create frontend/src/hooks/use-chat-auth.ts to wrap auth for ChatKit
- [ ] T012 Create frontend/src/hooks/use-chat-theme.ts to sync shadcn/ui with ChatKit theme

---

## Phase 3: User Story 1 - Chat Interface with OpenAI ChatKit (P1)

**Goal**: Render ChatKit interface with proper configuration.

### Skills Required: `/chatkit-ui`, `/styling-with-shadcn`

**Tests**: Can be tested by loading chat page and verifying interface renders.

- [ ] T013 [US1] Create frontend/src/app/(protected)/chat/layout.tsx with chat layout
- [ ] T014 [US1] Create frontend/src/app/(protected)/chat/page.tsx as main chat interface
- [ ] T015 [US1] Create frontend/src/app/(protected)/chat/components/chat-provider.tsx
- [ ] T016 [US1] Configure ChatProvider with CustomApiConfig pointing to backend
- [ ] T017 [US1] Implement theme mapping from shadcn/ui to ChatKit in use-chat-theme.ts
- [ ] T018 [US1] Add responsive design for mobile (< 768px) in chat layout
- [ ] T019 [US1] Test ChatKit interface renders correctly on page load

---

## Phase 4: User Story 2 - Custom Backend Adaptation (P1)

**Goal**: Connect ChatKit to CreatorVault backend, not OpenAI servers.

### Skills Required: `/chatkit-custom-backend`, `/frontend-backend-jwt-verification`

**Tests**: Can be tested by verifying network requests go to `/api/v1/chat/` not `api.openai.com`.

- [ ] T020 [US2] Implement fetch wrapper with JWT injection in use-chat-auth.ts
- [ ] T021 [US2] Configure CustomApiConfig to use `/api/v1/chat/chatkit-adapter`
- [ ] T022 [US2] Test JWT token is included in Authorization header
- [ ] T023 [US2] Create frontend/src/lib/api/chat-adapter.ts to normalize backend SSE
- [ ] T024 [US2] Implement SSE event format conversion (backend → ChatKit format)
- [ ] T025 [US2] Handle 401 errors gracefully and redirect to login
- [ ] T026 [US2] Test backend SSE streaming works correctly

---

## Phase 5: User Story 3 - Theming and Design System Alignment (P2)

**Goal**: Ensure ChatKit matches CreatorVault's shadcn/ui theme.

### Skills Required: `/modern-ui-ux-theming`, `/styling-with-shadcn`

**Parallel Execution**: Can be done in parallel with Phase 4.

**Tests**: Can be tested by switching themes and verifying visual consistency.

- [ ] T027 [P] [US3] Extract CSS variables from shadcn/ui theme in frontend/src/lib/theme.ts
- [ ] T028 [P] [US3] Map CSS variables to ChatKit color scheme objects
- [ ] T029 [US3] Implement theme change listener in use-chat-theme.ts
- [ ] T030 [US3] Sync ChatKit theme when application theme changes
- [ ] T031 [US3] Test light mode theme matches dashboard exactly
- [ ] T032 [US3] Test dark mode theme matches dashboard exactly
- [ ] T033 [US3] Verify border radius settings are applied correctly

---

## Phase 6: User Story 4 - ChatKit Widgets for Idea Management (P2)

**Goal**: Rich widgets for displaying ideas in chat stream.

### Skills Required: `/chatkit-widgets`, `/tool-design`

**Parallel Execution**: Can be done in parallel with Phase 5.

**Tests**: Can be tested by triggering MCP tools and verifying widget renders.

- [ ] T034 [P] [US4] Create frontend/src/app/(protected)/components/idea-card-widget.tsx
- [ ] T035 [P] [US4] Create frontend/src/app/(protected)/components/idea-list-widget.tsx
- [ ] T036 [P] [US4] Define widget schemas in ChatProvider config
- [ ] T037 [US4] Map backend MCP tool outputs to widget events
- [ ] T038 [US4] Test IdeaListWidget renders for `list_ideas` tool
- [ ] T039 [US4] Test IdeaCardWidget renders for single idea
- [ ] T040 [US4] Test widget interaction (click, save, edit) works

---

## Phase 7: User Story 5 - End-to-End Conversation History Management (P2)

**Goal**: Perfect history sync between frontend and backend.

### Skills Required: `/memory-systems`, `/openai-agent-sdk`, `/chatkit-ui`

**Tests**: Can be tested by reloading page and verifying history persists.

- [ ] T041 [US5] Implement frontend/src/lib/api/session-api.ts for CRUD operations
- [ ] T042 [US5] Fetch conversation history on session load in chat-provider.tsx
- [ ] T043 [US5] Sync local ChatKit state with fetched history
- [ ] T044 [US5] Implement optimistic UI for message sending
- [ ] T045 [US5] Sync new messages to backend immediately after completion
- [ ] T046 [US5] Test history loads correctly on page refresh (SC-005)
- [ ] T047 [US5] Test context window optimization (last N messages)

---

## Phase 8: Polish & Cross-Cutting Concerns

**Goal**: Error handling, performance, and accessibility.

**Parallel Execution**: Many tasks can run in parallel.

### Error Handling

- [ ] T048 [P] Implement error boundaries in chat layout and components
- [ ] T049 [P] Create frontend/src/components/chat-error-fallback.tsx
- [ ] T050 [P] Handle network errors gracefully with retry logic
- [ ] T051 [P] Handle malformed SSE events
- [ ] T052 Add user-friendly error messages for common failures

### Performance Optimization

- [ ] T053 [P] Implement lazy loading for large conversation histories
- [ ] T054 [P] Add message pagination for threads with 100+ messages
- [ ] T055 [P] Optimize theme calculations with useMemo
- [ ] T056 [P] Implement streaming buffer for smoother token delivery

### Accessibility

- [ ] T057 [P] Add ARIA labels to all interactive chat elements
- [ ] T058 [P] Ensure keyboard navigation works for entire chat UI
- [ ] T059 [P] Test screen reader compatibility with messages
- [ ] T060 [P] Verify WCAG AA compliance (color contrast, focus indicators)

### Documentation

- [ ] T061 [P] Create frontend/src/app/(protected)/chat/README.md
- [ ] T062 [P] Document ChatKit configuration and authentication flow
- [ ] T063 [P] Create widget development guide for future tool integrations

---

## Dependencies & Execution Order

### Story Dependencies

```
US1 Chat Interface ──► US2 Backend Adapter ──► US3 Theming
       │                  │                      │
       └──────────────────► US4 Widgets          │
                          │                      │
                          └──────────────────► US5 History
```

**Key Dependencies**:
- **US2 depends on US1**: Backend adapter needs working ChatKit interface
- **US3 can parallel with US2**: Theming independent of backend connection
- **US5 depends on US2**: History sync requires working backend integration
- **US4 can parallel with US2/US3**: Widgets independent once tools available

### Parallel Execution Opportunities

**Can Run in Parallel**:
- T001-T008 (Project setup tasks)
- T027-T033 (Theming tasks in US3)
- T034-T040 (Widget tasks in US4)
- T048-T060 (Error handling, performance, accessibility)

**Must Run Sequentially**:
- T013-T019 (US1 - Chat Interface setup)
- T020-T026 (US2 - Backend adaptation)
- T041-T047 (US5 - History management key flow)

---

## Success Criteria Validation

**SC-001 (Latency <200ms)**: Test T019, T026, T056
**SC-002 (Theme Consistency)**: Test T031, T032, T033
**SC-003 (100% Auth)**: Test T022
**SC-004 (Widget Integration)**: Test T038, T039, T040
**SC-005 (State Sync)**: Test T046, T047

---

## Skills Summary

| Skill | Tasks Count | Primary User Stories |
|-------|-------------|----------------------|
| `/chatkit-ui` | 8 | US1, US5 |
| `/styling-with-shadcn` | 9 | US1, US3 |
| `/chatkit-custom-backend` | 8 | US2 |
| `/better-auth-nextjs` | 6 | US2 |
| `/frontend-backend-jwt-verification` | 5 | US2 |
| `/modern-ui-ux-theming` | 7 | US3 |
| `/chatkit-widgets` | 7 | US4 |
| `/tool-design` | 5 | US4 |
| `/memory-systems` | 4 | US5 |
| `/openai-agent-sdk` | 3 | US5 |

**Total Tasks**: 63
**Total Parallelizable Tasks**: ~35 (55%)
**Estimated MVP Scope**: Tasks T001-T026 (26 tasks) → User Stories US1 + US2

---

## MVP Delivery Strategy

**Phase 1: MVP Completion (Weeks 1-2)**
- Complete T001 through T026
- Deliver User Story 1 and User Story 2
- Achievement: Working chat interface connected to backend

**Phase 2: Enhanced Experience (Weeks 3-4)**
- Complete Theming (US3) and Widgets (US4)
- Add polish and error handling
- Achievement: Professional-looking chat with idea management

**Phase 3: Production Ready (Week 5)**
- Complete History Management (US5)
- Full testing and optimization
- Achievement: All success criteria met
