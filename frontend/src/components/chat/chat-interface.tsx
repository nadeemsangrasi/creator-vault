/**
 * Main chat interface component
 * Combines sidebar, message display, and input composer
 */
"use client";

import { useEffect, useState } from "react";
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
    messages,
    setCurrentSession,
    addSession,
    setMessages,
    addMessage,
  } = useChatStore();

  const { sendMessage, isStreaming, error } = useChatStreaming();

  // Load messages when session changes
  useEffect(() => {
    if (currentSessionId) {
      loadMessages(currentSessionId);
    }
  }, [currentSessionId]);

  const loadMessages = async (sessionId: string) => {
    setLoadingMessages(true);
    const response = await chatApi.getMessages(sessionId, 100, 0);
    if (response.success && response.data) {
      setMessages(sessionId, response.data.messages);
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

    // Create new session if none exists
    if (!sessionId) {
      sessionId = await handleNewSession();
      if (!sessionId) {
        console.error("Failed to create session");
        return;
      }
    }

    // Add user message to UI immediately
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
  };

  const currentMessages = currentSessionId ? messages[currentSessionId] || [] : [];

  return (
    <div className={cn("flex h-screen bg-background", className)}>
      <SessionSidebar
        isOpen={isSidebarOpen}
        onToggle={() => setIsSidebarOpen(!isSidebarOpen)}
        onNewSession={handleNewSession}
      />

      <div className="flex flex-1 flex-col">
        {/* Messages area */}
        <div className="flex-1 overflow-y-auto">
          {loadingMessages ? (
            <div className="flex h-full items-center justify-center">
              <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
            </div>
          ) : currentMessages.length === 0 && !isStreaming ? (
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
            <MessageDisplay messages={currentMessages} />
          )}
        </div>

        {/* Error display */}
        {error && (
          <div className="border-t bg-destructive/10 px-4 py-2 text-sm text-destructive">
            {error}
          </div>
        )}

        {/* Input area */}
        <div className="border-t p-4">
          <InputComposer
            onSend={handleSendMessage}
            disabled={isStreaming}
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
