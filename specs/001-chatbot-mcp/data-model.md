# Data Model: MCP-Powered Chatbot Backend

## Entity Definitions

### ChatSession
**Description**: Represents a conversation thread with metadata and user association.

**Fields**:
- `id`: UUID (primary key, default: gen_random_uuid())
- `user_id`: UUID (foreign key to User, required)
- `title`: str (optional, max length: 200, default: "Untitled Conversation")
- `description`: str (optional, max length: 500)
- `created_at`: datetime (default: current_timestamp)
- `updated_at`: datetime (default: current_timestamp, onupdate: current_timestamp)
- `is_active`: bool (default: True)
- `model_used`: str (optional, max length: 100, e.g., "gpt-4", "claude-3-opus")

**Relationships**:
- One-to-many with ChatMessage (via session_id)
- Many-to-one with User (via user_id)

**Indexes**:
- idx_chatsession_user_id: Index on user_id for efficient user-based queries
- idx_chatsession_created_at: Index on created_at for chronological ordering

### ChatMessage
**Description**: Represents individual messages in a chat session with role, content, and metadata.

**Fields**:
- `id`: UUID (primary key, default: gen_random_uuid())
- `session_id`: UUID (foreign key to ChatSession, required)
- `role`: str (required, choices: "user", "assistant", "system", max length: 20)
- `content`: str (required, max length: 32768 - 32KB as per FR-015)
- `timestamp`: datetime (default: current_timestamp)
- `token_count`: int (optional, number of tokens in the message)
- `model_used`: str (optional, max length: 100)
- `parent_message_id`: UUID (optional, foreign key to ChatMessage for message threading)

**Relationships**:
- Many-to-one with ChatSession (via session_id)
- Self-referencing for message threading (via parent_message_id)

**Indexes**:
- idx_chatmessage_session_id: Index on session_id for session-based queries
- idx_chatmessage_timestamp: Index on timestamp for chronological ordering
- idx_chatmessage_role: Index on role for role-based queries

### MCPToolInvocation
**Description**: Tracks tool calls made during conversations with parameters and results.

**Fields**:
- `id`: UUID (primary key, default: gen_random_uuid())
- `session_id`: UUID (foreign key to ChatSession, required)
- `message_id`: UUID (foreign key to ChatMessage, optional, links to assistant message containing tool call)
- `tool_name`: str (required, max length: 100)
- `input_params`: JSON (required, contains the parameters passed to the tool)
- `result`: JSON (optional, contains the result returned by the tool)
- `status`: str (required, choices: "pending", "success", "failed", "timeout", max length: 20, default: "pending")
- `execution_start_time`: datetime (required, timestamp when tool execution started)
- `execution_end_time`: datetime (optional, timestamp when tool execution completed)
- `duration_ms`: int (optional, calculated duration in milliseconds)
- `error_message`: str (optional, max length: 1000, if status is "failed")

**Relationships**:
- Many-to-one with ChatSession (via session_id)
- Many-to-one with ChatMessage (via message_id, optional)

**Indexes**:
- idx_mcp_tool_invocation_session_id: Index on session_id for session-based queries
- idx_mcp_tool_invocation_tool_name: Index on tool_name for tool-specific queries
- idx_mcp_tool_invocation_status: Index on status for status-based queries

## Relationship Diagram

```
User (1) ←→ (Many) ChatSession (1) ←→ (Many) ChatMessage
                       ↓
                (Many) MCPToolInvocation
```

## Validation Rules

### ChatSession
- `user_id` must reference an existing User
- `title` cannot exceed 200 characters
- `description` cannot exceed 500 characters
- `model_used` must be one of the supported models (validated against OpenRouter API)

### ChatMessage
- `session_id` must reference an existing ChatSession
- `role` must be one of: "user", "assistant", "system"
- `content` cannot exceed 32KB (32768 characters) as per FR-015
- `token_count` must be >= 0 if provided
- `parent_message_id` must reference an existing ChatMessage in the same session if provided

### MCPToolInvocation
- `session_id` must reference an existing ChatSession
- `message_id` must reference an existing ChatMessage in the same session if provided
- `tool_name` must be one of the registered MCP tools
- `status` must be one of: "pending", "success", "failed", "timeout"
- `duration_ms` must be >= 0 if provided
- `execution_end_time` must be >= `execution_start_time` if both are provided

## State Transitions

### MCPToolInvocation Status Transitions
- `pending` → `success` (when tool execution completes successfully)
- `pending` → `failed` (when tool execution encounters an error)
- `pending` → `timeout` (when tool execution exceeds 30-second timeout per FR-016)

## Database Constraints

### Foreign Key Constraints
- ChatSession.user_id → User.id (CASCADE DELETE)
- ChatMessage.session_id → ChatSession.id (CASCADE DELETE)
- MCPToolInvocation.session_id → ChatSession.id (CASCADE DELETE)
- MCPToolInvocation.message_id → ChatMessage.id (SET NULL on delete)
- ChatMessage.parent_message_id → ChatMessage.id (SET NULL on delete)

### Check Constraints
- ChatMessage.content_length_check: LENGTH(content) <= 32768 (32KB limit)
- MCPToolInvocation.duration_positive: duration_ms >= 0
- MCPToolInvocation.timestamp_order: execution_end_time >= execution_start_time (when both present)

## Indexing Strategy

### Primary Query Patterns
1. User's chat sessions: ChatSession.user_id (covered by idx_chatsession_user_id)
2. Session messages: ChatMessage.session_id (covered by idx_chatmessage_session_id)
3. Chronological message retrieval: ChatMessage.timestamp (covered by idx_chatmessage_timestamp)
4. Tool usage analytics: MCPToolInvocation.tool_name, status (covered by respective indexes)

### Performance Considerations
- ChatMessage.content is TEXT type to accommodate up to 32KB limit
- UUID primary keys for distributed systems compatibility
- Composite indexes for complex queries if needed in the future
- Proper partitioning strategy for large-scale deployments (future consideration)

## Migration Plan

### Initial Schema
1. Create ChatSession table with basic fields
2. Create ChatMessage table with basic fields and relationship to ChatSession
3. Create MCPToolInvocation table with basic fields and relationships
4. Add indexes and constraints
5. Add sample data for testing

### Future Enhancements
- Add full-text search indexes on ChatMessage.content for search functionality
- Add encryption for sensitive message content if privacy requirements evolve
- Add partitioning by date for large-scale deployments
- Add archiving mechanism for old sessions to optimize storage