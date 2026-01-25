/**
 * Main chat interface component
 * Combines sidebar, message display, and input composer
 */
"use client";

import { useEffect, useState, useRef } from "react";
import { useChatStore } from "@/lib/store/chat-store";
import { useChatStreaming } from "@/hooks/use-chat-streaming";
import { chatApi } from "@/lib/api/chat";
import { MessageDisplay } from "./message-display";
import { InputComposer } from "./input-composer";
import { SessionSidebar } from "./session-sidebar";
import { Loader2 } from "lucide-react";
import { cn } from "@/lib/utils";

interface ChatInterfaceProps {
  className?: string;
}

export function ChatInterface({ className }: ChatInterfaceProps) {
  const [isSidebarOpen, setIsSidebarOpen] = useState(true);
  const [loadingMessages, setLoadingMessages] = useState(false);
  const [initializing, setInitializing] = useState(true);
  const [newSessionIds, setNewSessionIds] = useState<Set<string>>(new Set()); // Track new sessions

  const {
    currentSessionId,
    sessions,
    messages,
    setCurrentSession,
    addSession,
    setMessages,
    addMessage,
    streamingSessionId,
    resetStreaming,
    setSessions,
  } = useChatStore();

  const { sendMessage, isStreaming, error } = useChatStreaming();

  // Only disable input if streaming is for the current session
  const isStreamingForCurrentSession = isStreaming && streamingSessionId === currentSessionId;

  // Initialize: Load sessions from API on mount
  useEffect(() => {
    const initialize = async () => {
      setInitializing(true);

      // Always start fresh - no currentSessionId on mount
      // This ensures users see the welcome screen
      setCurrentSession(null);

      // Load sessions from API
      const response = await chatApi.listSessions(50, 0, true);
      if (response.success && response.data) {
        setSessions(response.data.sessions);
      } else {
        console.error("Failed to load sessions:", response.error);
      }

      setInitializing(false);
    };
    initialize();
  }, []);

  // Load messages when session changes
  useEffect(() => {
    if (currentSessionId) {
      // If we're streaming for a different session, reset streaming state
      if (isStreaming && streamingSessionId && streamingSessionId !== currentSessionId) {
        resetStreaming();
      }

      // Check if this is a newly created session (hasn't had messages yet)
      const isNewSession = newSessionIds.has(currentSessionId);

      if (!isNewSession) {
        // Always load messages from API for existing sessions
        // This ensures we have the latest data
        loadMessages(currentSessionId);
      }
    }
  }, [currentSessionId]);

  // Don't auto-select first session - let user start fresh
  // User will create new session when they send first message

  const loadMessages = async (sessionId: string) => {
    setLoadingMessages(true);
    const response = await chatApi.getMessages(sessionId, 100, 0);
    if (response.success && response.data) {
      // Replace messages entirely to avoid duplicates
      setMessages(sessionId, response.data.messages);
    } else {
      console.error("Failed to load messages:", response.error);
    }
    setLoadingMessages(false);
  };

  const handleNewSession = async (): Promise<string | null> => {
    const response = await chatApi.createSession({
      title: "New Conversation",
    });

    if (response.success && response.data) {
      const newSession = response.data;

      // Add to sessions list
      addSession(newSession);

      // Initialize empty messages array for this session
      setMessages(newSession.id, []);

      // Mark this as a new session so we don't try to load messages
      setNewSessionIds(prev => new Set(prev).add(newSession.id));

      // Set as current session
      setCurrentSession(newSession.id);

      return newSession.id;
    }

    console.error("Failed to create session:", response.error);
    return null;
  };

  const handleSendMessage = async (message: string) => {
    try {
      let sessionId = currentSessionId;
      let isNewSession = false;

      // Create new session if none exists
      if (!sessionId) {
        sessionId = await handleNewSession();
        if (!sessionId) {
          throw new Error("Failed to create session");
        }
        isNewSession = true;

        // Wait for store to update with new session
        await new Promise(resolve => setTimeout(resolve, 100));
      }

      // Add optimistic user message now that we have a session ID
      const userMessage = {
        id: crypto.randomUUID(),
        session_id: sessionId,
        role: "user" as const,
        content: message,
        timestamp: new Date().toISOString(),
      };
      addMessage(sessionId, userMessage);

      // Send message and stream response
      await sendMessage({
        message,
        session_id: sessionId,
        stream: true,
      });

      // Remove from newSessionIds after first message is sent
      // This allows subsequent visits to load messages from API
      setNewSessionIds(prev => {
        const updated = new Set(prev);
        updated.delete(sessionId);
        return updated;
      });

      // If this was a new session, update title in background
      if (isNewSession) {
        const title = generateSessionTitle(message);
        chatApi.updateSession(sessionId, { title }).then(updateResponse => {
          if (updateResponse.success && updateResponse.data) {
            const updatedSession = updateResponse.data;
            const { updateSession } = useChatStore.getState();
            updateSession(sessionId, { title: updatedSession.title });
          }
        }).catch(err => {
          console.error("Failed to update title:", err);
        });
      }

    } catch (error) {
      console.error("Error sending message:", error);
      throw error;
    }
  };

  // Generate a meaningful session title from the first message
  const generateSessionTitle = (message: string): string => {
    // Truncate to first 50 characters and add ellipsis if needed
    const maxLength = 50;
    const cleaned = message.trim().replace(/\s+/g, ' ');

    if (cleaned.length <= maxLength) {
      return cleaned;
    }

    // Try to break at a word boundary
    const truncated = cleaned.substring(0, maxLength);
    const lastSpace = truncated.lastIndexOf(' ');

    if (lastSpace > maxLength * 0.7) {
      return truncated.substring(0, lastSpace) + '...';
    }

    return truncated + '...';
  };

  const currentMessages = currentSessionId ? messages[currentSessionId] || [] : [];

  // Show loading UI while initializing
  if (initializing) {
    return (
      <div className={cn("flex h-full w-full bg-background overflow-hidden items-center justify-center", className)}>
        <div className="flex flex-col items-center gap-4">
          <Loader2 className="h-12 w-12 animate-spin text-primary" />
          <div className="text-center">
            <p className="text-lg font-medium">Setting up chat...</p>
            <p className="text-sm text-muted-foreground">Just a moment</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className={cn("flex h-full w-full bg-background overflow-hidden", className)}>
      <SessionSidebar
        isOpen={isSidebarOpen}
        onToggle={() => setIsSidebarOpen(!isSidebarOpen)}
        onNewSession={handleNewSession}
      />

      <div className="flex flex-1 flex-col min-w-0 h-full overflow-hidden">
        {/* Messages area */}
        <div className="flex-1 overflow-y-auto overflow-x-hidden min-h-0">
          {loadingMessages ? (
            <div className="flex h-full items-center justify-center">
              <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
            </div>
          ) : currentMessages.length === 0 && !isStreamingForCurrentSession ? (
            <div className="flex h-full flex-col items-center justify-center text-center p-8">
              <h2 className="text-2xl font-semibold mb-2">
                Welcome to CreatorVault Chat
              </h2>
              <p className="text-muted-foreground max-w-md">
                Start a conversation with our AI assistant to brainstorm content
                ideas, get suggestions, and manage your creative projects.
              </p>
            </div>
          ) : (
            <MessageDisplay
              messages={currentMessages}
              sessionId={currentSessionId}
              isLoadingMessages={loadingMessages}
            />
          )}
        </div>

        {/* Error display */}
        {error && (
          <div className="border-t bg-destructive/10 px-4 py-2 text-sm text-destructive">
            {error}
          </div>
        )}

        {/* Input area */}
        <div className="border-t p-4 shrink-0">
          <InputComposer
            onSend={handleSendMessage}
            disabled={isStreamingForCurrentSession}
            placeholder={
              currentSessionId
                ? "Type your message..."
                : "Start a new conversation..."
            }
          />
        </div>
      </div>
    </div>
  );
}
