/**
 * TypeScript types for chat functionality
 * Matches backend API schemas and data models
 */

export type ChatRole = "user" | "assistant" | "system";

export type MCPToolStatus = "pending" | "success" | "failed" | "timeout" | "cancelled";

export type StreamEventType =
  | "message_created"
  | "token"
  | "tool_call"
  | "tool_result"
  | "completion"
  | "error";

export interface ChatSession {
  id: string;
  user_id: string;
  title: string;
  description?: string;
  model_used?: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface ChatMessage {
  id: string;
  session_id: string;
  role: ChatRole;
  content: string;
  token_count?: number;
  model_used?: string;
  parent_message_id?: string;
  timestamp: string;
}

export interface MCPToolInvocation {
  id: string;
  session_id: string;
  message_id?: string;
  tool_name: string;
  status: MCPToolStatus;
  execution_start_time: string;
  execution_end_time?: string;
  duration_ms?: number;
  error_message?: string;
}

export interface ChatSessionCreate {
  title?: string;
  description?: string;
  model?: string;
}

export interface ChatSessionUpdate {
  title?: string;
  description?: string;
  is_active?: boolean;
}

export interface ChatStreamRequest {
  message: string;
  session_id?: string;
  model?: string;
  temperature?: number;
  stream?: boolean;
}

export interface ChatSessionListResponse {
  sessions: ChatSession[];
  total: number;
  limit: number;
  offset: number;
  has_more: boolean;
}

export interface ChatMessageListResponse {
  messages: ChatMessage[];
  total: number;
  limit: number;
  offset: number;
  has_more: boolean;
}

export interface StreamEvent {
  event: StreamEventType;
  data: any;
}

export interface TokenEvent {
  token: string;
}

export interface ToolCallEvent {
  tool_name: string;
  arguments: Record<string, any>;
}

export interface ToolResultEvent {
  tool_name: string;
  result: any;
}

export interface CompletionEvent {
  finish_reason: string;
  usage?: {
    input_tokens: number;
    output_tokens: number;
  };
}

export interface ErrorEvent {
  error: string;
  code?: string;
}

// Frontend-specific types for UI state management
export interface ActiveToolCall {
  toolName: string;
  status: MCPToolStatus;
  startTime: Date;
  endTime?: Date;
}

export interface ChatUIState {
  currentSessionId: string | null;
  isStreaming: boolean;
  streamingMessage: string;
  sessions: ChatSession[];
  messages: ChatMessage[];
  isFloatingWidgetOpen: boolean;
  unreadCount: number;
  activeToolCall: ActiveToolCall | null;
  error: string | null;
}
