# Data Model: Chatbot Frontend Architecture

## Overview
This document defines the data structures and models for the chatbot frontend architecture, based on the functional requirements and entities identified in the specification.

## Core Entities

### ChatInterface
**Description**: Main chat interface with sidebar containing history management and input area

**Fields**:
- id: string (unique identifier for the chat interface instance)
- userId: string (reference to authenticated user)
- currentSessionId: string (currently active chat session)
- isFloating: boolean (whether the chat is in floating mode)
- position: { x: number, y: number } (position coordinates when floating)
- isVisible: boolean (visibility state)
- sidebarExpanded: boolean (sidebar expanded/collapsed state)
- lastActive: Date (timestamp of last activity)

**Validation**:
- userId must be valid authenticated user
- currentSessionId must reference existing ChatSession
- position coordinates must be valid screen coordinates

### FloatingChatWidget
**Description**: Persistent chat interface element that appears on all pages, containing conversation history and input controls

**Fields**:
- id: string (unique identifier for the widget instance)
- userId: string (reference to authenticated user)
- isOpen: boolean (expanded/collapsed state)
- minimized: boolean (minimized state)
- unreadCount: number (count of unread messages)
- lastMessagePreview: string (preview of last message)
- position: { x: number, y: number } (position coordinates)
- size: { width: number, height: number } (dimensions when expanded)
- notificationEnabled: boolean (whether notifications are enabled)

**Validation**:
- userId must be valid authenticated user
- unreadCount must be >= 0
- position coordinates must be valid screen coordinates
- size dimensions must be within reasonable bounds

### MCPToolIndicator
**Description**: Visual component that shows real-time status of agent tool usage with appropriate loading/success/error states

**Fields**:
- id: string (unique identifier for the tool indicator)
- toolName: string (name of the MCP tool being executed)
- status: 'loading' | 'success' | 'error' | 'cancelled' (execution status)
- startTime: Date (when tool execution started)
- endTime?: Date (when tool execution completed, optional)
- parameters: object (parameters passed to the tool)
- result?: object (result from tool execution, optional)
- error?: string (error message if status is 'error', optional)

**Validation**:
- toolName must be valid registered MCP tool
- status must be one of allowed values
- startTime must be before endTime (if endTime exists)
- parameters must match tool schema

### ChatSession
**Description**: Represents a conversation thread that persists across page navigations and widget states, limited to 100 sessions per user with unlimited messages per session

**Fields**:
- id: string (unique identifier for the session)
- userId: string (reference to authenticated user)
- title: string (session title, auto-generated or user-defined)
- createdAt: Date (when session was created)
- updatedAt: Date (when session was last updated)
- lastMessageAt?: Date (timestamp of last message in session)
- isActive: boolean (whether session is currently active)
- isArchived: boolean (whether session is archived)
- metadata: object (additional session metadata)

**Validation**:
- userId must be valid authenticated user
- title must not exceed 200 characters
- createdAt must be before updatedAt
- Limited to 100 sessions per user
- isActive and isArchived cannot both be true

### ChatMessage
**Description**: Individual message within a chat session

**Fields**:
- id: string (unique identifier for the message)
- sessionId: string (reference to parent ChatSession)
- userId: string (reference to authenticated user who sent message)
- role: 'user' | 'assistant' | 'system' (sender role)
- content: string (message content)
- createdAt: Date (when message was created)
- status: 'sent' | 'delivered' | 'read' | 'error' (delivery status)
- parentId?: string (reference to parent message if part of thread)
- toolCallIds?: string[] (references to MCP tools used in response)
- metadata: object (additional message metadata)

**Validation**:
- sessionId must reference existing ChatSession
- userId must be valid authenticated user
- role must be one of allowed values
- content must not exceed 10,000 characters
- status progression must follow logical sequence

## Relationships

### User to ChatSession
- One-to-many relationship
- One user can have multiple chat sessions
- Sessions are filtered by userId for security

### ChatSession to ChatMessage
- One-to-many relationship
- One session contains many messages
- Messages are ordered by createdAt

### ChatMessage to MCPToolIndicator
- One-to-many relationship
- One message can trigger multiple tool executions
- Tools are linked to messages via toolCallIds

### User to FloatingChatWidget
- One-to-one relationship
- Each user has one floating widget state
- Widget state is personalized per user

## State Transitions

### ChatSession States
- `active` ↔ `inactive` (based on user interaction)
- `active` → `archived` (user action)
- `archived` → `active` (user action)

### ChatMessage States
- `sent` → `delivered` → `read` (progression)
- `sent` → `error` (failure)

### MCPToolIndicator States
- `loading` → `success` (completion)
- `loading` → `error` (failure)
- `loading` → `cancelled` (user cancellation)

## Data Validation Rules

1. **Authentication**: All entities must be associated with a valid authenticated user
2. **Ownership**: Users can only access their own chat sessions and messages
3. **Size Limits**: Message content limited to 10,000 characters
4. **Session Limits**: Maximum of 100 sessions per user
5. **Timestamp Validation**: Creation times must be before update times
6. **Role Validation**: Only valid roles ('user', 'assistant', 'system') allowed
7. **Status Validation**: Status values must follow predefined enums

## Performance Considerations

1. **Indexing**: ChatSession.userId and ChatMessage.sessionId should be indexed
2. **Pagination**: ChatMessage retrieval should be paginated (e.g., 50 messages per page)
3. **Caching**: Recent messages should be cached in browser storage
4. **Archival**: Old sessions should be moved to archive storage tier