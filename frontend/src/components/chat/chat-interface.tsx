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
  } = useChatStore();

  const { sendMessage, isStreaming, error } = useChatStreaming();

  // Only disable input if streaming is for the current session
  const isStreamingForCurrentSession = isStreaming && streamingSessionId === currentSessionId;

  // Load messages when session changes
  useEffect(() => {
    if (currentSessionId) {
      console.log("🔀 Session changed to:", currentSessionId);

      // If we're streaming for a different session, reset streaming state
      if (isStreaming && streamingSessionId && streamingSessionId !== currentSessionId) {
        console.log("⚠️ Switching away from streaming session, resetting streaming state");
        resetStreaming();
      }

      loadMessages(currentSessionId);
    }
  }, [currentSessionId]);

  // Don't auto-select first session - let user start fresh
  // User will create new session when they send first message

  const loadMessages = async (sessionId: string) => {
    console.log("📨 Loading messages for session:", sessionId);
    setLoadingMessages(true);
    const response = await chatApi.getMessages(sessionId, 100, 0);
    if (response.success && response.data) {
      console.log("✅ Loaded", response.data.messages.length, "messages for session:", sessionId);
      // Replace messages entirely to avoid duplicates
      setMessages(sessionId, response.data.messages);
    } else {
      console.error("❌ Failed to load messages:", response.error);
    }
    setLoadingMessages(false);
  };

  const handleNewSession = async (): Promise<string | null> => {
    const response = await chatApi.createSession({
      title: "New Conversation",
    });

    if (response.success && response.data) {
      addSession(response.data);
      setCurrentSession(response.data.id);
      return response.data.id;
    }
    return null;
  };

  const handleSendMessage = async (message: string) => {
    let sessionId = currentSessionId;
    let isNewSession = false;

    console.log("📤 Sending message to session:", sessionId);

    // Create new session if none exists
    if (!sessionId) {
      console.log("🆕 No session exists, creating new one");
      sessionId = await handleNewSession();
      if (!sessionId) {
        console.error("❌ Failed to create session");
        return;
      }
      isNewSession = true;
      console.log("✅ Created new session:", sessionId);
    }

    // Add user message to UI immediately (optimistic update)
    const optimisticMessageId = crypto.randomUUID();
    const userMessage = {
      id: optimisticMessageId,
      session_id: sessionId,
      role: "user" as const,
      content: message,
      timestamp: new Date().toISOString(),
    };
    console.log("➕ Adding optimistic user message:", optimisticMessageId);
    addMessage(sessionId, userMessage);

    // Send message and stream response
    console.log("🚀 Starting stream for session:", sessionId);
    await sendMessage({
      message,
      session_id: sessionId,
      stream: true,
    });

    console.log("✅ Stream request completed for session:", sessionId);

    // If this was a new session, generate a meaningful title from the first message
    if (isNewSession) {
      const title = generateSessionTitle(message);
      console.log("📝 Updating session title to:", title);
      const updateResponse = await chatApi.updateSession(sessionId, { title });
      if (updateResponse.success && updateResponse.data) {
        // Update the session in the store with the new title
        const updatedSession = updateResponse.data;
        const { updateSession } = useChatStore.getState();
        updateSession(sessionId, { title: updatedSession.title });
        console.log("✅ Session title updated in store:", updatedSession.title);
      }
    }

    // Note: Messages are updated via SSE events (message_created)
    // No need to reload messages here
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
