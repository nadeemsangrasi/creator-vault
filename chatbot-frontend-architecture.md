# CreatorVault Phase 3: Chatbot Frontend Architecture

**Status:** Phase 3 - AI-Powered Chatbot (In Planning)
**Last Updated:** 2026-01-22
**Document Type:** Architecture Design Document (ADD)

---

## 1. Executive Summary

Phase 3 introduces an **AI-powered chatbot interface** to CreatorVault's frontend, utilizing the **OpenAI ChatKit UI** framework adapted for our custom backend.

- **Frontend:** Next.js 16 with OpenAI ChatKit UI Integration
- **State Management:** ChatKit's built-in state management
- **Streaming:** ChatKit's native stream handling via custom backend adapter
- **Integration:** Custom `fetch` wrapper for ChatKit to secure API endpoints
- **UI/UX:** Customizable ChatKit theme matching CreatorVault's 2026 design system

### Key Goals
✅ Leverage production-ready ChatKit UI components for speed and quality
✅ Adapt ChatKit to consume CreatorVault's custom FastAPI/SSE endpoints
✅ Seamless integration with "Ideas" management via ChatKit Widgets
✅ Consistent theming using ChatKit's theming engine
✅ Secure authentication passing Better Auth tokens to ChatKit

---

## 2. System Architecture Overview

```mml
┌─────────────────────────────────────────────────────────────┐
│                     Frontend (Next.js 16)                    │
│                                                               │
│  ┌──────────────────────────────────────────────────────┐   │
│  │   Chat Layout (src/app/(protected)/chat/layout.tsx)    │   │
│  │                                                      │   │
│  │  ┌───────────────┐  ┌─────────────────────────────┐  │   │
│  │  │ Chat Sidebar  │  │      ChatKit Interface      │  │   │
│  │  │ - Session List│  │      (@openai/chatkit-react)│  │   │
│  │  │ - New Chat    │  │                             │  │   │
│  │  │               │  │  ┌───────────────────────┐  │  │   │
│  │  │               │  │  │  ChatKit Components   │  │  │   │
│  │  │               │  │  │  - Thread             │  │  │   │
│  │  │               │  │  │  - Composer           │  │  │   │
│  │  └───────────────┘  │  │  - Starters           │  │  │   │
│  │                     │  └───────────────────────┘  │  │   │
│  │                     └──────────────┬──────────────┘  │   │
│  └────────────────────────────────────┼─────────────────┘   │
│                                       │ Custom fetch        │
│                                       │ adapter             │
│                                       ▼                     │
└───────────────────────────────────────┼─────────────────────┘
                                        │
┌───────────────────────────────────────▼─────────────────────┐
│                  FastAPI Backend                            │
│           (Adapts ChatKit protocol <-> Custom logic)        │
└─────────────────────────────────────────────────────────────┘
```

---

## 3. Scope and Dependencies

### In Scope

- **Chat Interface:** Implementation using `@openai/chatkit-react`
- **Backend Adapter:** Frontend fetch wrapper to handle Auth & API pathing
- **Theming:** Configuring ChatKit theme to match shadcn/ui & Tailwind variables
- **Widgets:** potentially using ChatKit widget system for custom UI elements
- **History:** Implementing ChatKit's history interface if compatible, or building custom sidebar

### External Dependencies

- **@openai/chatkit-react:** Main UI library
- **lucide-react:** Icons for surrounding UI
- **shadcn/ui:** For non-chat components (sidebar, settings)

---

## 4. Key Architectural Decisions & Rationale

### 4.1 UI Framework: OpenAI ChatKit
**Decision:** Use `@openai/chatkit-react` instead of building custom chat components.
**Rationale:** Provides a polished, production-ready chat experience out-of-the-box (streaming, markdown, code highlighting, tool calls interactions) drastically reducing dev time.

### 4.2 Backend Integration: Custom API Config
**Decision:** Use ChatKit's `CustomApiConfig` to point to our FastAPI backend.
**Rationale:** Allows us to keep our custom backend logic (MCP tools, database storage) while using the high-quality frontend library. We will use the `fetch` override to inject JWT headers.

### 4.3 Theming Strategy
**Decision:** Map shadcn/ui CSS variables (radius, accent colors) to ChatKit's `theme` config.
**Rationale:** Ensures the chat interface feels native to the rest of the application without fighting CSS specificity.

---

## 5. API Integration Strategy

### 5.1 ChatKit Configuration
We will configure `ChatKit` provider with a custom endpoint strategy.

```typescript
// src/components/chat/chat-provider.tsx

import { ChatKit } from '@openai/chatkit-react';
import { useAuth } from '@/lib/auth'; // Hypothetical auth hook
import { useTheme } from 'next-themes';

export function ChatProvider({ children }) {
  const { session } = useAuth();
  const { theme } = useTheme();

  const chatKitOptions = {
    api: {
      url: '/api/v1/chat/chatkit-adapter', // Dedicated adapter endpoint if needed
      fetch: async (url, options) => {
        // Inject auth token
        const headers = {
          ...options.headers,
          Authorization: `Bearer ${session?.token}`,
        };
        return fetch(url, { ...options, headers });
      }
    },
    theme: {
      colorScheme: theme === 'dark' ? 'dark' : 'light',
      // Map shadcn variables
      // color: { ... }
    }
  };

  return (
    <ChatKit options={chatKitOptions}>
      {children}
    </ChatKit>
  );
}
```

**Note:** The backend might need an adapter endpoint (`/chatkit-adapter`) if standard endpoints don't match ChatKit's expected JSON format exactly.

### 5.2 Streaming
ChatKit handles the SSE reading internally when provided with a compatible endpoint.

---

## 6. Implementation Roadmap

### Phase 3.1: Setup & Theming (Week 1)
- [ ] Install `@openai/chatkit-react`
- [ ] Create `ChatProvider` wrapper with Auth injection
- [ ] Configure `theme` to match shadcn/ui (colors, fonts, radius)

### Phase 3.2: Connectivity (Week 2)
- [ ] Implement `CustomApiConfig` in frontend
- [ ] Ensure backend `/stream` endpoint (or adapter) emits ChatKit-compatible events
- [ ] Verify streaming and tool call rendering in UI

### Phase 3.3: Polish & Widgets (Week 3)
- [ ] Customize "Starter" questions
- [ ] Implement custom "Widgets" for displaying "Ideas" cards inside chat
- [ ] Integrate Sidebar session management with ChatKit's current thread ID mechanism
