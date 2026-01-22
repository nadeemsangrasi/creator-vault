# Data Model: Chatbot Frontend

**Feature**: Chatbot Frontend with OpenAI ChatKit

## Overview

This document defines the frontend data entities and their relationships for CreatorVault's chatbot interface. These models represent the client-side view of chat functionality that maps to backend entities.

## Core Entities

### 1. ChatThread

Represents a conversation session, mapping to backend `ChatSession`.

**TypeScript Interface:**
```typescript
interface ChatThread {
  id: string;           // UUID format
  userId: string;       // From JWT sub claim (Better Auth)
  title: string;        // Thread title or headline
  description?: string; // Optional description
  modelUsed?: string;   // Model identifier (e.g., "openai/gpt-4")
  isActive: boolean;    // Whether thread is active/archived
  createdAt: Date;      // Creation timestamp
  updatedAt: Date;      // Last update timestamp
}
```

**Validation Rules:**
- `id`: Required, valid UUID v4 format
- `userId`: Required, matches authenticated user
- `title`: Required, max 200 characters
- `description`: Optional, max 500 characters if present
- `modelUsed`: Optional, max 100 characters
- `isActive`: Required, boolean
- Timestamps: ISO 8601 format

**Relationships:**
- One `ChatThread` has many `ChatMessage` (1:N)
- Belongs to one `User` (N:1)

---

### 2. ChatMessage

Represents an individual message in a conversation, mapping to backend `ChatMessage`.

**TypeScript Interface:**
```typescript
interface ChatMessage {
  id: string;                    // UUID format
  sessionId: string;             // Foreign key to ChatThread
  role: 'user' | 'assistant' | 'system'; // Message sender role
  content: string;               // Message content (max 32768 chars)
  tokenCount?: number;          // Optional token count
  modelUsed?: string;           // Model used for generation
  parentMessageId?: string;     // For threading/replies
  timestamp: Date;              // Message creation time
}
```

**Validation Rules:**
- `id`: Required, valid UUID v4 format
- `sessionId`: Required, references existing ChatThread
- `role`: Required, enum value (user/assistant/system)
- `content`: Required, 1-32768 characters
- `tokenCount`: Optional, non-negative integer if present
- `modelUsed`: Optional, max 100 characters
- `parentMessageId`: Optional, valid UUID if present
- `timestamp`: Required, ISO 8601 format

**Relationships:**
- Belongs to one `ChatThread` (N:1)
- May reference parent `ChatMessage` for threading (self-referential)

---

### 3. ChatConfig

Configuration object for ChatKit setup, not persisted to backend.

**TypeScript Interface:**
```typescript
interface ChatConfig {
  api: {
    url: string;              // Backend endpoint URL
    domainKey: string;        // Required for ChatKit init
    fetch: typeof fetch;      // Custom fetch with auth injection
  };
  theme: {
    colorScheme: 'light' | 'dark';
    colors: {
      accent?: {
        primary: string;      // CSS color value
        level?: number;
      };
    };
    radius: 'none' | 'small' | 'medium' | 'large' | 'round';
  };
  widgets?: Record<string, WidgetConfig>;
}
```

**Validation Rules:**
- `api.url`: Required, valid URL string
- `api.domainKey`: Required, non-empty string
- `api.fetch`: Required, function matching fetch signature
- `theme.colorScheme`: Required, enum value
- `theme.colors.accent.primary`: Required, valid CSS color
- `theme.radius`: Required, enum value

**Relationships:**
- Singleton configuration per ChatProvider instance
- Not persisted, created dynamically from CSS variables

---

### 4. Widget Entities

Custom entities for ChatKit widget system to render rich tool outputs.

#### 4.1 IdeaCardWidget

Renders a single idea as a card in the chat stream.

**TypeScript Interface:**
```typescript
interface IdeaCardWidget {
  type: 'idea_card';
  data: {
    id: string;               // Idea UUID
    title: string;            // Idea title
    notes?: string;           // Optional description
    tags: string[];           // Array of tag strings
    stage: 'idea' | 'outline' | 'draft' | 'published';
    priority: 'low' | 'medium' | 'high';
    actions?: {
      save?: boolean;
      edit?: boolean;
      delete?: boolean;
    };
  };
}
```

**Validation Rules:**
- `type`: Required, literal 'idea_card'
- `data.id`: Required, valid UUID
- `data.title`: Required, 1-200 characters
- `data.stage`: Required, enum value
- `data.priority`: Required, enum value
- `data.tags`: Array of strings, max 50 chars per tag

#### 4.2 IdeaListWidget

Renders a list of ideas as a collapsible list.

**TypeScript Interface:**
```typescript
interface IdeaListWidget {
  type: 'idea_list';
  data: {
    ideas: Array<{
      id: string;
      title: string;
      stage: string;
      priority: string;
    }>;
    total: number;
    hasMore: boolean;
  };
}
```

**Validation Rules:**
- `type`: Required, literal 'idea_list'
- `data.ideas`: Required, non-empty array
- Each idea in list has required id, title, stage, priority
- `data.total`: Required, non-negative integer
- `data.hasMore`: Required, boolean

---

## State Transitions

### ChatThread Lifecycle

```
active ──► archived
   │          ▲
   │          │
   └──────────┘
     (created)
```

- **active → archived**: When user deletes or archives a conversation
- Archived threads still exist in database but are hidden from default list

### ChatMessage States

No state machine - messages are immutable once created. Status tracked implicitly by presence in thread.

---

## Data Flow

### Message Sending Flow

```
User types → Frontend (optimistic UI)
    ↓
ChatProvider fetch wrapper adds JWT
    ↓
POST /api/v1/chat/stream (with adapter)
    ↓
Backend processes → SSE stream
    ↓
Frontend receives events → ChatKit updates UI
    ↓
Message persisted → Backend saves to DB
```

### Theme Sync Flow

```
Theme provider changes CSS variables
    ↓
useChatTheme hook detects change
    ↓
Maps variables to ChatKit theme format
    ↓
ChatKit re-renders with new theme
    ↓
UI updates instantly without flash
```

### Widget Rendering Flow

```
Backend tool returns structured data
    ↓
Chatkit-adapter formats as widget event
    ↓
ChatKit receives widget event
    ↓
Widget component renders based on type
    ↓
User interacts → Event sent to backend
    ↓
State updates in ChatKit thread
```

---

## Validation Summary

All entities follow these validation principles:
1. **Required fields**: Never null/undefined unless explicitly marked optional
2. **Format validation**: UUIDs, dates, enums validated before use
3. **Length constraints**: String fields have proper max lengths
4. **Type safety**: Full TypeScript strict mode compliance
5. **Immutability**: Message objects immutable once created

All validation rules enforced both at:
- **Runtime**: Via Zod schemas or similar
- **Compile time**: Via TypeScript strict mode

This ensures data integrity throughout the frontend application lifecycle.
