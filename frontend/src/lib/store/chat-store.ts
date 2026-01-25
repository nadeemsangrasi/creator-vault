/**
 * Zustand store for chat state management
 * Manages sessions, messages, streaming state, and floating widget
 */
import { create } from "zustand";
import { persist } from "zustand/middleware";
import type {
  ChatSession,
  ChatMessage,
  ActiveToolCall,
  MCPToolStatus,
} from "@/types/chat";

interface ChatState {
  // Session management
  currentSessionId: string | null;
  sessions: ChatSession[];

  // Message management
  messages: Record<string, ChatMessage[]>; // sessionId -> messages[]

  // Streaming state
  isStreaming: boolean;
  streamingMessage: string;
  streamingSessionId: string | null;

  // Floating widget state
  isFloatingWidgetOpen: boolean;
  unreadCount: number;

  // Tool call tracking
  activeToolCall: ActiveToolCall | null;

  // Error handling
  error: string | null;

  // Actions
  setCurrentSession: (sessionId: string | null) => void;
  addSession: (session: ChatSession) => void;
  updateSession: (sessionId: string, updates: Partial<ChatSession>) => void;
  removeSession: (sessionId: string) => void;
  setSessions: (sessions: ChatSession[]) => void;

  addMessage: (sessionId: string, message: ChatMessage) => void;
  setMessages: (sessionId: string, messages: ChatMessage[]) => void;
  clearMessages: (sessionId: string) => void;

  setIsStreaming: (isStreaming: boolean) => void;
  setStreamingMessage: (message: string) => void;
  appendStreamingMessage: (token: string) => void;
  setStreamingSessionId: (sessionId: string | null) => void;
  resetStreaming: () => void;

  setIsFloatingWidgetOpen: (isOpen: boolean) => void;
  toggleFloatingWidget: () => void;
  incrementUnreadCount: () => void;
  clearUnreadCount: () => void;

  setActiveToolCall: (toolCall: ActiveToolCall | null) => void;
  updateToolCallStatus: (status: MCPToolStatus, endTime?: Date) => void;

  setError: (error: string | null) => void;
  clearError: () => void;

  // Reset all state
  reset: () => void;
}

const initialState = {
  currentSessionId: null,
  sessions: [],
  messages: {},
  isStreaming: false,
  streamingMessage: "",
  streamingSessionId: null,
  isFloatingWidgetOpen: false,
  unreadCount: 0,
  activeToolCall: null,
  error: null,
};

export const useChatStore = create<ChatState>()(
  persist(
    (set, get) => ({
      ...initialState,

      // Session actions
      setCurrentSession: (sessionId) => set({ currentSessionId: sessionId }),

      addSession: (session) =>
        set((state) => {
          // Check if session already exists to prevent duplicates
          const exists = state.sessions.some(s => s.id === session.id);
          if (exists) {
            // Update existing session instead of adding duplicate
            return {
              sessions: state.sessions.map(s =>
                s.id === session.id ? session : s
              ),
            };
          }
          return {
            sessions: [session, ...state.sessions],
          };
        }),

      updateSession: (sessionId, updates) =>
        set((state) => ({
          sessions: state.sessions.map((s) =>
            s.id === sessionId ? { ...s, ...updates } : s
          ),
        })),

      removeSession: (sessionId) =>
        set((state) => {
          const newMessages = { ...state.messages };
          delete newMessages[sessionId];
          return {
            sessions: state.sessions.filter((s) => s.id !== sessionId),
            messages: newMessages,
            currentSessionId:
              state.currentSessionId === sessionId
                ? null
                : state.currentSessionId,
          };
        }),

      setSessions: (sessions) => set({ sessions }),

      // Message actions
      addMessage: (sessionId, message) =>
        set((state) => {
          const existingMessages = state.messages[sessionId] || [];
          // Check if message already exists to prevent duplicates
          const exists = existingMessages.some(m => m.id === message.id);
          if (exists) {
            // Update existing message instead of adding duplicate
            return {
              messages: {
                ...state.messages,
                [sessionId]: existingMessages.map(m =>
                  m.id === message.id ? message : m
                ),
              },
            };
          }
          return {
            messages: {
              ...state.messages,
              [sessionId]: [...existingMessages, message],
            },
          };
        }),

      setMessages: (sessionId, messages) =>
        set((state) => ({
          messages: {
            ...state.messages,
            [sessionId]: messages,
          },
        })),

      clearMessages: (sessionId) =>
        set((state) => {
          const newMessages = { ...state.messages };
          delete newMessages[sessionId];
          return { messages: newMessages };
        }),

      // Streaming actions
      setIsStreaming: (isStreaming) => set({ isStreaming }),

      setStreamingMessage: (message) => set({ streamingMessage: message }),

      appendStreamingMessage: (token) =>
        set((state) => ({
          streamingMessage: state.streamingMessage + token,
        })),

      setStreamingSessionId: (sessionId) =>
        set({ streamingSessionId: sessionId }),

      resetStreaming: () =>
        set({
          isStreaming: false,
          streamingMessage: "",
          streamingSessionId: null,
          activeToolCall: null, // Also clear tool call state
          error: null, // Clear any streaming errors
        }),

      // Floating widget actions
      setIsFloatingWidgetOpen: (isOpen) =>
        set({ isFloatingWidgetOpen: isOpen }),

      toggleFloatingWidget: () =>
        set((state) => ({
          isFloatingWidgetOpen: !state.isFloatingWidgetOpen,
          unreadCount: !state.isFloatingWidgetOpen ? 0 : state.unreadCount,
        })),

      incrementUnreadCount: () =>
        set((state) => ({
          unreadCount: state.unreadCount + 1,
        })),

      clearUnreadCount: () => set({ unreadCount: 0 }),

      // Tool call actions
      setActiveToolCall: (toolCall) => set({ activeToolCall: toolCall }),

      updateToolCallStatus: (status, endTime) =>
        set((state) => ({
          activeToolCall: state.activeToolCall
            ? { ...state.activeToolCall, status, endTime }
            : null,
        })),

      // Error actions
      setError: (error) => set({ error }),

      clearError: () => set({ error: null }),

      // Reset
      reset: () => set(initialState),
    }),
    {
      name: "chat-storage",
      partialize: (state) => ({
        // Only persist these fields - NOT currentSessionId
        // This ensures users always start with welcome screen
        sessions: state.sessions,
        messages: state.messages,
        isFloatingWidgetOpen: state.isFloatingWidgetOpen,
        unreadCount: state.unreadCount,
      }),
    }
  )
);
