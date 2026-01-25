/**
 * Floating chat widget component
 * Provides instant access to chat from any page
 */
"use client";

import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { MessageCircle, X, Minimize2, Maximize2, Plus } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import { cn } from "@/lib/utils";
import { useChatStore } from "@/lib/store/chat-store";
import { useChatStreaming } from "@/hooks/use-chat-streaming";
import { chatApi } from "@/lib/api/chat";
import { MessageDisplay } from "./message-display";
import { InputComposer } from "./input-composer";

export function FloatingChatWidget() {
  const [isMinimized, setIsMinimized] = useState(false);
  const [loadingMessages, setLoadingMessages] = useState(false);
  const [newSessionIds, setNewSessionIds] = useState<Set<string>>(new Set()); // Track new sessions

  const {
    isFloatingWidgetOpen,
    toggleFloatingWidget,
    unreadCount,
    clearUnreadCount,
    currentSessionId,
    messages,
    addSession,
    setCurrentSession,
    addMessage,
    setMessages,
  } = useChatStore();

  const { sendMessage, isStreaming } = useChatStreaming();

  // Clear unread count when widget is opened
  useEffect(() => {
    if (isFloatingWidgetOpen) {
      clearUnreadCount();
    }
  }, [isFloatingWidgetOpen, clearUnreadCount]);

  // Load messages when session changes - only if not already loaded
  useEffect(() => {
    if (isFloatingWidgetOpen && currentSessionId) {
      // Check if this is a newly created session
      const isNewSession = newSessionIds.has(currentSessionId);

      if (!isNewSession) {
        // Always load messages from API for existing sessions
        loadMessages(currentSessionId);
      }
    }
  }, [currentSessionId, isFloatingWidgetOpen]);

  const loadMessages = async (sessionId: string) => {
    setLoadingMessages(true);
    const response = await chatApi.getMessages(sessionId, 50, 0);
    if (response.success && response.data) {
      setMessages(sessionId, response.data.messages);
    }
    setLoadingMessages(false);
  };

  const handleNewSession = async () => {
    const response = await chatApi.createSession({
      title: "Quick Chat",
    });

    if (response.success && response.data) {
      const sessionData = response.data;
      addSession(sessionData);

      // Initialize empty messages array for this session
      setMessages(sessionData.id, []);

      // Mark this as a new session so we don't try to load messages
      setNewSessionIds(prev => new Set(prev).add(sessionData.id));

      // Set as current session
      setCurrentSession(sessionData.id);
    } else {
      console.error("Failed to create session");
    }
  };

  const handleSendMessage = async (message: string) => {
    let sessionId = currentSessionId;

    // Create new session if none exists
    if (!sessionId) {
      const response = await chatApi.createSession({
        title: "Quick Chat",
      });

      if (response.success && response.data) {
        const sessionData = response.data;
        addSession(sessionData);

        // Initialize empty messages array for this session
        setMessages(sessionData.id, []);

        // Mark this as a new session so we don't try to load messages
        setNewSessionIds(prev => new Set(prev).add(sessionData.id));

        setCurrentSession(sessionData.id);
        sessionId = sessionData.id;
      } else {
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

    // Remove from newSessionIds after first message is sent
    setNewSessionIds(prev => {
      const updated = new Set(prev);
      updated.delete(sessionId);
      return updated;
    });
  };

  const currentMessages = currentSessionId ? messages[currentSessionId] || [] : [];

  return (
    <div className="fixed bottom-6 right-6 z-50">
      <AnimatePresence mode="wait">
        {!isFloatingWidgetOpen ? (
          // Collapsed button
          <motion.div
            key="button"
            initial={{ scale: 0 }}
            animate={{ scale: 1 }}
            exit={{ scale: 0 }}
            transition={{ type: "spring", stiffness: 260, damping: 20 }}
          >
            <Button
              onClick={toggleFloatingWidget}
              size="icon"
              className="relative h-14 w-14 rounded-full shadow-lg"
            >
              <MessageCircle className="h-6 w-6" />
              {unreadCount > 0 && (
                <Badge
                  variant="destructive"
                  className="absolute -right-1 -top-1 h-6 w-6 rounded-full p-0 flex items-center justify-center"
                >
                  {unreadCount > 9 ? "9+" : unreadCount}
                </Badge>
              )}
            </Button>
          </motion.div>
        ) : (
          // Expanded widget
          <motion.div
            key="widget"
            initial={{ opacity: 0, y: 20, scale: 0.95 }}
            animate={{
              opacity: 1,
              y: 0,
              scale: 1,
              height: isMinimized ? "60px" : "min(700px, calc(100vh - 100px))",
            }}
            exit={{ opacity: 0, y: 20, scale: 0.95 }}
            transition={{ type: "spring", stiffness: 260, damping: 20 }}
            className={cn(
              "flex flex-col bg-background border rounded-lg shadow-2xl overflow-hidden",
              isMinimized ? "w-80" : "w-[500px]"
            )}
          >
            {/* Header */}
            <div className="flex items-center justify-between border-b p-3 bg-muted/50 shrink-0">
              <div className="flex items-center gap-2">
                <MessageCircle className="h-5 w-5" />
                <h3 className="font-semibold">Chat Assistant</h3>
              </div>
              <div className="flex items-center gap-1">
                <Button
                  variant="ghost"
                  size="icon"
                  onClick={handleNewSession}
                  className="h-8 w-8"
                  title="New chat"
                >
                  <Plus className="h-4 w-4" />
                </Button>
                <Button
                  variant="ghost"
                  size="icon"
                  onClick={() => setIsMinimized(!isMinimized)}
                  className="h-8 w-8"
                  title={isMinimized ? "Maximize" : "Minimize"}
                >
                  {isMinimized ? (
                    <Maximize2 className="h-4 w-4" />
                  ) : (
                    <Minimize2 className="h-4 w-4" />
                  )}
                </Button>
                <Button
                  variant="ghost"
                  size="icon"
                  onClick={toggleFloatingWidget}
                  className="h-8 w-8"
                  title="Close"
                >
                  <X className="h-4 w-4" />
                </Button>
              </div>
            </div>

            {/* Content - only show when not minimized */}
            {!isMinimized && (
              <>
                {/* Messages */}
                <ScrollArea className="flex-1 p-4 min-h-0">
                  {currentMessages.length === 0 && !isStreaming ? (
                    <div className="flex h-full flex-col items-center justify-center text-center p-4">
                      <MessageCircle className="h-12 w-12 text-muted-foreground/50 mb-2" />
                      <p className="text-sm text-muted-foreground">
                        Start a conversation with our AI assistant
                      </p>
                    </div>
                  ) : (
                    <MessageDisplay
                      messages={currentMessages}
                      sessionId={currentSessionId}
                      isLoadingMessages={loadingMessages}
                    />
                  )}
                </ScrollArea>

                {/* Input */}
                <div className="border-t p-3 shrink-0">
                  <InputComposer
                    onSend={handleSendMessage}
                    disabled={isStreaming}
                    placeholder="Type your message..."
                  />
                </div>
              </>
            )}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
