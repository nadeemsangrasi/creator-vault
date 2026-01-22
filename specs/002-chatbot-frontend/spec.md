# Feature Specification: Chatbot Frontend with OpenAI ChatKit

**Feature Branch**: `002-chatbot-frontend`
**Created**: 2026-01-22
**Status**: DRAFT
**Input**: "@chatbot-frontend-architecture.md create US accordingly"

## User Scenarios & Testing

### User Story 1 - Chat Interface with OpenAI ChatKit (Priority: P1)

As a content creator, I want to use a polished, responsive chat interface powered by OpenAI ChatKit, so that I can have a seamless conversation experience with the AI that feels high-quality and native to the application.

**Why this priority**: Using a production-ready UI framework significantly reduces development time and ensures a high-quality user experience compared to building a chat UI from scratch. It is the foundation of the frontend implementation.

**Skills Available**: `/chatkit-ui`, `/styling-with-shadcn`, `/chatkit-custom-backend`

**Acceptance Scenarios**:

1. **Given** user navigates to the chat page, **When** the page loads, **Then** the ChatKit interface renders correctly with the input composer, thread view, and starter prompts.
2. **Given** user types a message, **When** they press send, **Then** the message appears in the thread immediately (optimistic UI) and the AI response begins streaming.
3. **Given** the chat interface is active, **When** the window is resized, **Then** the layout adjusts responsively, maintaining usability on both desktop and mobile.

### User Story 2 - Custom Backend Adaptation (Priority: P1)

As a privacy-conscious user, I want the ChatKit UI to connect _strictly_ to my self-hosted FastAPI backend instead of OpenAI's servers, so that my data remains within my controlled infrastructure and I can leverage my custom MCP tools.

**Why this priority**: Integrating the UI with the custom backend is critical for privacy and functionality. ChatKit defaults to OpenAI's API, so explicitly reconfiguring it to use the `CustomApiConfig` adapter pattern is essential to prevent data leakage and enable custom tool usage.

**Skills Available**: `/chatkit-custom-backend`

**Acceptance Scenarios**:

1. **Given** the chat interface initializes, **When** it sends a message, **Then** the network request goes to `/api/v1/chat/stream` (local backend) and NOT `api.openai.com`.
2. **Given** user is logged in, **When** ChatKit sends the request, **Then** the custom fetch wrapper injects the user's JWT token, ensuring the backend can authorize the session.
3. **Given** the custom backend returns a response, **When** the data format differs from OpenAI's standard, **Then** the frontend adapter normalizes the stream so ChatKit renders it correctly without errors.

### User Story 3 - Theming and Design System Alignment (Priority: P2)

As a user who appreciates good design, I want the chat interface to visually match the rest of the CreatorVault application (colors, fonts, rounding), so that the experience feels consistent and professional.

**Why this priority**: A jarring visual disconnect between the chat and the dashboard lowers perceived quality. "2026-style" design consistency is a key project goal.

**Skills Available**: `/modern-ui-ux-theming`, `/styling-with-shadcn`

**Acceptance Scenarios**:

1. **Given** the application is in "Light" mode, **When** the chat interface loads, **Then** it uses the light color scheme with correct accent colors from shadcn/ui variables.
2. **Given** the application is in "Dark" mode, **When** the chat interface loads, **Then** it uses the dark color scheme effectively without manual toggling.
3. **Given** global border radius settings (e.g., rounded-md), **When** chat bubbles and inputs render, **Then** they reflect the system's border radius preferences.

### User Story 4 - ChatKit Widgets for Idea Management (Priority: P2)

As a creative user, I want to see rich "Idea Cards" directly in the chat stream when the AI generates or retrieves content ideas, so that I can easily view details and take actions like "Save" or "Edit" without leaving the flow.

**Why this priority**: This leverages the "Widgets" capability of ChatKit to provide richer interaction than plain text, deeply integrating the chat with the "Idea Management" core feature.

**Skills Available**: `/chatkit-widgets`, `/tool-design`

**Acceptance Scenarios**:

1. **Given** the AI uses a tool to "list ideas", **When** the result is returned, **Then** a custom "Idea List" widget renders in the chat stream instead of raw JSON.
2. **Given** the AI proposes a new idea, **When** it is presented, **Then** an "Idea Preview" widget appears allowing the user to confirm creation.
3. **Given** a widget is displayed, **When** user interacts with it (e.g., clicks a button), **Then** the action works visually and updates the chat context if needed.

### User Story 5 - End-to-End Conversation History Management (Priority: P2)

As a user engaged in long creative sessions, I want my conversation history to be perfectly synchronized and contextually optimized, so that the AI remembers relevant details without losing context or getting confused by too much noise.

**Why this priority**: Seamless history management is crucial for user trust and productivity. The frontend must display the correct thread state, and the backend must feed the Agent an optimized context window to ensure high-quality responses while managing token costs.

**Skills Available**: `/memory-systems`, `/openai-agent-sdk`, `/chatkit-ui`

**Acceptance Scenarios**:

1. **Given** a user opens an existing session, **When** the page loads, **Then** the full message history is fetched from the backend and rendered in the ChatKit thread view in the correct order.
2. **Given** a long conversation exists, **When** the user sends a new message, **Then** the backend intelligently selects/summarizes the relevant context window (e.g., last K messages + pinned context) to pass to the Agent, ensuring the response is relevant.
3. **Given** a new message is streaming, **When** it completes, **Then** the frontend state updates to include the full message in the local history immediately, ensuring accurate persistent state without a page refresh.

### Edge Cases

- What happens when the backend connection drops mid-stream?
- How does the UI behave if the backend returns a non-standard error structure?
- What if the user switches themes while a chat is active?
- How are large code blocks or markdown tables rendered on mobile screens?

## Requirements

### Implementation Constraints

- **IC-001**: Implementation **MUST** strictly utilize the specific skills identified in each User Story (e.g., `/chatkit-ui`, `/better-auth-nextjs`) to ensure adherence to project standards and proven patterns.

### Functional Requirements

- **FR-001**: System **MUST** implement `ChatProvider` wrapping `@openai/chatkit-react` with custom configuration.
- **FR-002**: System **MUST** use `CustomApiConfig` to override `url` and `fetch` for backend communication.
- **FR-003**: System **MUST** inject the current user's JWT token into the `Authorization` header of all ChatKit requests.
- **FR-004**: System **MUST** synchronize ChatKit's `theme` prop with the application's current enabled theme (light/dark) and CSS variables.
- **FR-005**: System **MUST** support streaming responses (SSE) compatible with ChatKit's event format or implement a frontend adapter to normalize it.
- **FR-006**: System **MUST** provide a responsive sidebar for "Session/Thread" management (List, Create, Delete) linked to the main chat view.
- **FR-007**: System **MUST** render Markdown content within chat messages correctly.
- **FR-008**: System **SHOULD** implement at least one custom Widget type (e.g., `IdeaCard`) for tool outputs.
- **FR-009**: Backend **MUST** support intelligent context window selection (e.g., most recent N messages) to optimize Agent performance and token usage.
- **FR-010**: Frontend **MUST** synchronize local thread state with the backend immediately after message completion to ensure history persistence.

### Key Entities

- **ChatThread**: Front-end representation of a backend `ChatSession`, maintained in ChatKit state.
- **ChatMessage**: Individual interactions, including text content and potential tool/widget payloads.
- **ChatConfig**: Configuration object for API endpoints and Headers.

## Success Criteria

### Measurable Outcomes

- **SC-001**: **Latency**: First token of AI response appears in the UI within 200ms of receipt from network (perceived instant).
- **SC-002**: **Consistency**: Chat UI colors and fonts match the main dashboard with 100% accuracy (verified by visual inspection against design tokens).
- **SC-003**: **Reliability**: 100% of API requests from ChatKit include valid Authentication headers.
- **SC-004**: **Integration**: "Idea Widgets" successfully render structured data for at least 90% of relevant tool outputs.
- **SC-005**: **State Sync**: Frontend chat history matches backend state exactly after page reload for 100% of tested sessions.

## Clarifications

None required. Architecture document provided clear direction on framework, integration pattern, and theming.

## Assumptions

- The backend's SSE stream format is standard enough to be consumed by ChatKit, or a lightweight client-side adapter can normalize the event stream.
- `src/lib/auth` provides a stable hook (e.g., `useAuth`) to access the raw JWT token.
- shadcn/ui themes are implemented using standard CSS variables (`--primary`, `--radius`, etc.) that can be queried or passed to JS.
