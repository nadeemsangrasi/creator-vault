# Research & Technical Decisions: Chatbot Frontend

**Feature**: Chatbot Frontend with OpenAI ChatKit

## Research Findings

### 1. ChatKit SSE Format Compatibility

**Decision**: Implement a dedicated adapter endpoint (`/api/v1/chat/chatkit-adapter`) that normalizes our SSE events to ChatKit's expected format.

**Rationale**: ChatKit expects specific event types (`thread.message.created`, `thread.message.delta`, `thread.run.completed`) while our backend uses custom events (`message_created`, `token`, `completion`). An adapter layer provides clean separation and allows both formats to coexist without breaking existing clients.

**Implementation Strategy**:
- Backend creates `/api/v1/chat/chatkit-adapter` endpoint
- Frontend ChatProvider points to this adapter endpoint via CustomApiConfig
- Adapter converts our custom SSE format to ChatKit's protocol
- Maintains backward compatibility with existing streaming endpoints

**Alternatives Considered**: Modifying the main streaming endpoint, but rejected to avoid breaking existing API consumers and to maintain cleaner separation of concerns.

**Sources**:
- ChatKit documentation on event streaming protocol
- OpenAI ChatKit Advanced Samples repository
- FastAPI streaming response documentation

---

### 2. Context Window Optimization Strategy

**Decision**: Use a sliding window of last 20 messages + 5 most relevant messages via semantic similarity.

**Rationale**: Balances token usage with conversation coherence. Fixed window size is predictable and easy to configure, while adding semantic relevance ensures important context isn't lost.

**Implementation Details**:
- Base window: Last 20 messages (configurable via `CHAT_CONTEXT_WINDOW_SIZE` env var)
- Additional context: Top 5 most semantically similar messages from earlier conversation
- Use embeddings similarity (cosine similarity) to determine relevance
- Configurable per user/model based on token limits

**Alternatives Considered**:
- Full conversation history: Rejected due to excessive token costs and performance degradation
- Fixed window only: Rejected as it loses important historical context
- Summarization: Rejected as too complex and may lose nuance

**Sources**:
- OpenAI Agents SDK documentation on context management
- Token optimization best practices for conversational AI
- Similar implementations in LangChain and LlamaIndex

---

### 3. CustomApiConfig `domainKey` Requirement

**Decision**: Use a static domain key like "creatorvault-local" as ChatKit requires it for initialization but doesn't validate it when using CustomApiConfig.

**Rationale**: The `domainKey` field is mandatory in ChatKit's TypeScript types but ChatKit doesn't functionally validate or use it when `url` and `fetch` are provided via CustomApiConfig. We can use any non-empty string.

**Implementation**:
```typescript
const chatKitOptions = {
  api: {
    url: '/api/v1/chat/chatkit-adapter',
    domainKey: 'creatorvault-local', // Required but not validated
    fetch: customFetchWithAuth
  }
}
```

**Alternatives Considered**:
- Attempting to bypass the field: Rejected as TypeScript compilation would fail
- Using actual domain: Rejected as unnecessary and could cause privacy concerns
- Making it configurable: Rejected as over-engineering for a non-functional field

**Sources**:
- ChatKit TypeScript type definitions
- CustomApiConfig interface documentation
- Community implementations of custom backends with ChatKit

---

### 4. Theme Synchronization Strategy

**Decision**: Use React effect with MutationObserver to watch for CSS variable changes and update ChatKit theme dynamically.

**Rationale**: shadcn/ui themes are implemented via CSS custom properties. By watching these variables and mapping them to ChatKit's theme object, we ensure perfect visual consistency without hardcoding values.

**Implementation Approach**:
- Create `useChatTheme()` hook that:
  - Reads CSS variables (`--primary`, `--radius`, etc.) on mount
  - Uses MutationObserver to watch for changes
  - Maps variables to ChatKit theme format
  - Returns theme object for ChatProvider
- Supports both light and dark mode switching
- Automatically syncs with system preference changes

**Alternatives Considered**:
- Hardcoded theme mapping: Rejected as doesn't adapt to theme changes
- Manual theme provider: Rejected as redundant with existing shadcn/ui setup
- CSS-in-JS theming: Rejected as conflicts with Tailwind/shadcn approach

**Sources**:
- shadcn/ui theming documentation
- CSS Custom Properties and MutationObserver APIs
- ChatKit theme customization examples

---

### 5. JWT Token Management

**Decision**: Use a React custom hook that wraps Better Auth's session management with automatic token refresh handling.

**Rationale**: Better Auth handles token lifecycle, but we need to ensure tokens are fresh when ChatKit makes requests. The hook will automatically trigger re-auth on 401 responses.

**Implementation**:
```typescript
function useChatAuth() {
  const { session } = useAuth() // Better Auth hook
  const token = session?.token

  const fetchWithAuth = useCallback(async (url, options = {}) => {
    const headers = {
      ...options.headers,
      Authorization: `Bearer ${token}`,
    }

    const response = await fetch(url, { ...options, headers })

    if (response.status === 401) {
      // Trigger re-authentication flow
      await signOut()
      router.push('/login')
    }

    return response
  }, [token])

  return { fetchWithAuth, token }
}
```

**Alternatives Considered**:
- Manual token injection: Rejected as doesn't handle refresh
- API middleware: Rejected as too complex for this use case
- Storing token in localStorage: Rejected as security risk

**Sources**:
- Better Auth session management docs
- JWT best practices for SPAs
- React hooks patterns for authentication

---

### 6. Widget Architecture for Tool Outputs

**Decision**: Implement ChatKit custom widgets using their Widget API with React components for each tool type.

**Rationale**: ChatKit provides a Widget system that allows rendering custom UI for structured data. This enables rich interactions for idea management directly in the chat flow.

**Widget Types**:
- **IdeaListWidget**: Displays list of ideas with title, stage, priority
- **IdeaPreviewWidget**: Shows single idea details with action buttons
- **ConfirmationWidget**: For user confirmations (save, delete)

**Implementation**:
- Define widget schemas in ChatKit config
- Create React components for each widget type
- Handle widget interactions (button clicks, form submissions)
- Update chat context based on widget actions

**Alternatives Considered**:
- Plain text tool outputs: Rejected as poor UX
- Custom chat bubbles: Rejected as breaks ChatKit's widget system
- External UI modals: Rejected as disrupts conversational flow

**Sources**:
- ChatKit Widget API documentation
- React component patterns for dynamic UIs
- Tool output rendering examples from ChatKit samples

---

### 7. Responsive Design Strategy

**Decision**: Mobile-first approach with collapsible sidebar and adaptive composer size.

**Rationale**: Chat interface must work seamlessly on mobile devices. The sidebar collapses to a drawer on small screens, and message bubbles adapt to available width.

**Implementation Details**:
- Breakpoint: md (768px) - below this, sidebar becomes drawer
- Composer: Fixed at bottom on mobile, expandable on desktop
- Message bubbles: Full width on mobile, conversational layout on desktop
- Touch targets: Minimum 44px for all interactive elements

**Alternatives Considered**:
- Desktop-first: Rejected as poor mobile experience
- Separate mobile UI: Rejected as maintenance burden
- Always sidebar: Rejected as uses too much screen space on mobile

**Sources**:
- Mobile-first responsive design principles
- Touch target accessibility guidelines (WCAG)
- Chat UI patterns from modern messaging apps

---

## Summary of Decisions

All major technical questions for the Chatbot Frontend implementation have been resolved. The research shows that:

1. **ChatKit can work with our custom backend** via adapter pattern
2. **Context management is feasible** with sliding window approach
3. **Authentication integrates cleanly** with Better Auth
4. **Theme sync is achievable** via CSS variable observation
5. **Widgets enhance UX** for idea management tools

No critical ambiguities remain. All decisions are documented with rationale and alternatives considered.
