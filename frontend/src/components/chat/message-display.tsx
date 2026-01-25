/**
 * Message display component for rendering chat messages
 * Handles user and assistant messages with proper styling
 */
"use client";

import { useEffect, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { User, Bot, Loader2 } from "lucide-react";
import { cn } from "@/lib/utils";
import type { ChatMessage } from "@/types/chat";
import { MCPToolIndicator } from "./mcp-tool-indicator";
import { useChatStore } from "@/lib/store/chat-store";

interface MessageDisplayProps {
  messages: ChatMessage[];
  sessionId: string | null; // Add sessionId prop
  className?: string;
}

export function MessageDisplay({ messages, sessionId, className }: MessageDisplayProps) {
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const { isStreaming, streamingMessage, streamingSessionId, activeToolCall } = useChatStore();

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streamingMessage, isStreaming]);

  // Check if we're waiting for a response (user sent message but no streaming yet)
  // IMPORTANT: Only show for THIS session, not all sessions
  const lastMessage = messages[messages.length - 1];
  const isWaitingForResponse =
    lastMessage?.role === "user" &&
    !isStreaming &&
    !streamingMessage &&
    sessionId !== null; // Only show if we have a valid session

  // Only show streaming for THIS session (not any other session)
  const isStreamingForThisSession = isStreaming && streamingSessionId === sessionId;
  const hasStreamingMessageForThisSession = streamingMessage && streamingSessionId === sessionId;

  // Debug logging
  useEffect(() => {
    if (sessionId) {
      console.log(`🎨 MessageDisplay for session ${sessionId}:`, {
        isStreaming,
        streamingSessionId,
        isStreamingForThisSession,
        hasStreamingMessageForThisSession,
        messageCount: messages.length,
      });
    }
  }, [isStreaming, streamingSessionId, sessionId, messages.length]);

  return (
    <div className={cn("flex flex-col gap-4 p-4 w-full max-w-full", className)}>
      <AnimatePresence mode="popLayout">
        {messages.map((message) => (
          <MessageBubble key={message.id} message={message} />
        ))}

        {/* Thinking indicator - shows after user message before streaming starts */}
        {isWaitingForResponse && (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className="flex gap-3"
          >
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary">
              <Bot className="h-5 w-5 text-primary-foreground" />
            </div>
            <div className="flex-1 space-y-2">
              <div className="rounded-lg bg-muted p-3">
                <div className="flex items-center gap-2 text-sm text-muted-foreground">
                  <Loader2 className="h-4 w-4 animate-spin" />
                  <span>Thinking...</span>
                </div>
              </div>
            </div>
          </motion.div>
        )}

        {/* Streaming message - only show for current session */}
        {isStreamingForThisSession && hasStreamingMessageForThisSession && (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className="flex gap-3"
          >
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary">
              <Bot className="h-5 w-5 text-primary-foreground" />
            </div>
            <div className="flex-1 space-y-2">
              <div className="rounded-lg bg-muted p-3">
                <p className="text-sm whitespace-pre-wrap">{streamingMessage}</p>
                <div className="mt-2 flex items-center gap-2 text-xs text-muted-foreground">
                  <Loader2 className="h-3 w-3 animate-spin" />
                  <span>Generating...</span>
                </div>
              </div>
              {activeToolCall && <MCPToolIndicator />}
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      <div ref={messagesEndRef} />
    </div>
  );
}

interface MessageBubbleProps {
  message: ChatMessage;
}

function MessageBubble({ message }: MessageBubbleProps) {
  const isUser = message.role === "user";
  const isSystem = message.role === "system";

  if (isSystem) {
    return (
      <motion.div
        initial={{ opacity: 0, scale: 0.95 }}
        animate={{ opacity: 1, scale: 1 }}
        exit={{ opacity: 0, scale: 0.95 }}
        className="flex justify-center"
      >
        <div className="rounded-lg bg-muted px-4 py-2 text-xs text-muted-foreground">
          {message.content}
        </div>
      </motion.div>
    );
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -10 }}
      className={cn("flex gap-3", isUser && "flex-row-reverse")}
    >
      <div
        className={cn(
          "flex h-8 w-8 shrink-0 items-center justify-center rounded-full",
          isUser ? "bg-primary" : "bg-muted"
        )}
      >
        {isUser ? (
          <User className="h-5 w-5 text-primary-foreground" />
        ) : (
          <Bot className="h-5 w-5" />
        )}
      </div>
      <div className="flex-1 space-y-1 min-w-0">
        <div
          className={cn(
            "rounded-lg p-3 break-words",
            isUser
              ? "bg-primary text-primary-foreground ml-auto max-w-[80%]"
              : "bg-muted max-w-[90%]"
          )}
        >
          <p className="text-sm whitespace-pre-wrap break-words">{message.content}</p>
        </div>
        <p className="text-xs text-muted-foreground px-1">
          {new Date(message.timestamp).toLocaleTimeString([], {
            hour: "2-digit",
            minute: "2-digit",
          })}
        </p>
      </div>
    </motion.div>
  );
}
