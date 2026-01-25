/**
 * Session sidebar component for chat history management
 * Displays list of chat sessions with selection and actions
 */
"use client";

import { useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  MessageSquare,
  Plus,
  ChevronLeft,
  ChevronRight,
  Trash2,
  MoreVertical,
  Loader2,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { cn } from "@/lib/utils";
import { useChatStore } from "@/lib/store/chat-store";
import { chatApi } from "@/lib/api/chat";
import type { ChatSession } from "@/types/chat";

interface SessionSidebarProps {
  isOpen: boolean;
  onToggle: () => void;
  onNewSession: () => void;
  className?: string;
}

export function SessionSidebar({
  isOpen,
  onToggle,
  onNewSession,
  className,
}: SessionSidebarProps) {
  const {
    sessions,
    currentSessionId,
    setCurrentSession,
    setSessions,
    removeSession,
  } = useChatStore();
  const [loading, setLoading] = useState(false);

  // Load sessions on mount - always fetch fresh from API
  useEffect(() => {
    loadSessions();
  }, []);

  // Reload sessions when a new session is added
  useEffect(() => {
    // Disabled automatic reload to prevent overwriting updated titles
    // Sessions are updated via the store when titles change
  }, [sessions.length]);

  const loadSessions = async () => {
    setLoading(true);
    const response = await chatApi.listSessions(50, 0, true);
    if (response.success && response.data) {
      setSessions(response.data.sessions);
    }
    setLoading(false);
  };

  const handleDeleteSession = async (sessionId: string) => {
    // Optimistic UI update - remove immediately
    const sessionToDelete = sessions.find((s) => s.id === sessionId);
    removeSession(sessionId);

    // If we deleted the current session, switch to another or clear
    if (sessionId === currentSessionId) {
      const remainingSessions = sessions.filter((s) => s.id !== sessionId);
      if (remainingSessions.length > 0) {
        setCurrentSession(remainingSessions[0].id);
      } else {
        setCurrentSession(null);
      }
    }

    // Make API call
    const response = await chatApi.deleteSession(sessionId);

    // If API call failed, restore the session
    if (!response.success && sessionToDelete) {
      setSessions([...sessions]);
      if (sessionId === currentSessionId) {
        setCurrentSession(sessionId);
      }
    }
  };

  return (
    <motion.div
      initial={false}
      animate={{ width: isOpen ? 280 : 0 }}
      transition={{ duration: 0.3, ease: "easeInOut" }}
      className={cn(
        "relative border-r bg-background overflow-hidden",
        className
      )}
    >
      <div className="flex h-full flex-col">
        {/* Header */}
        <div className="flex items-center justify-between border-b p-4">
          <h2 className="text-lg font-semibold">Chats</h2>
          <Button
            variant="ghost"
            size="icon"
            onClick={onNewSession}
            title="New chat"
          >
            <Plus className="h-5 w-5" />
          </Button>
        </div>

        {/* Sessions list */}
        <ScrollArea className="flex-1 overflow-y-auto overflow-x-hidden">
          <div className="space-y-1 p-2">
            {loading ? (
              <div className="flex flex-col items-center justify-center py-8">
                <Loader2 className="h-8 w-8 animate-spin text-muted-foreground mb-2" />
                <p className="text-sm text-muted-foreground">Loading chats...</p>
              </div>
            ) : (
              <>
                <AnimatePresence mode="popLayout">
                  {sessions.map((session) => (
                    <SessionItem
                      key={session.id}
                      session={session}
                      isActive={session.id === currentSessionId}
                      onSelect={() => setCurrentSession(session.id)}
                      onDelete={() => handleDeleteSession(session.id)}
                    />
                  ))}
                </AnimatePresence>

                {sessions.length === 0 && (
                  <div className="flex flex-col items-center justify-center py-8 text-center">
                    <MessageSquare className="h-12 w-12 text-muted-foreground/50 mb-2" />
                    <p className="text-sm text-muted-foreground">
                      No conversations yet
                    </p>
                    <p className="text-xs text-muted-foreground mt-1">
                      Start a new chat to begin
                    </p>
                  </div>
                )}
              </>
            )}
          </div>
        </ScrollArea>
      </div>

      {/* Toggle button */}
      <Button
        variant="ghost"
        size="icon"
        onClick={onToggle}
        className="absolute -right-10 top-4 h-8 w-8"
      >
        {isOpen ? (
          <ChevronLeft className="h-4 w-4" />
        ) : (
          <ChevronRight className="h-4 w-4" />
        )}
      </Button>
    </motion.div>
  );
}

interface SessionItemProps {
  session: ChatSession;
  isActive: boolean;
  onSelect: () => void;
  onDelete: () => void;
}

function SessionItem({
  session,
  isActive,
  onSelect,
  onDelete,
}: SessionItemProps) {
  return (
    <motion.div
      layout
      initial={{ opacity: 0, x: -20 }}
      animate={{ opacity: 1, x: 0 }}
      exit={{ opacity: 0, x: -20 }}
      className={cn(
        "group relative flex items-center gap-2 rounded-lg p-3 cursor-pointer transition-colors",
        isActive ? "bg-primary/10 text-primary" : "hover:bg-muted"
      )}
      onClick={onSelect}
    >
      <MessageSquare className="h-4 w-4 shrink-0" />
      <div className="flex-1 overflow-hidden">
        <p className="truncate text-sm font-medium">{session.title}</p>
        <p className="truncate text-xs text-muted-foreground">
          {new Date(session.updated_at).toLocaleDateString()}
        </p>
      </div>

      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <Button
            variant="ghost"
            size="icon"
            className="h-8 w-8 opacity-0 group-hover:opacity-100"
            onClick={(e) => e.stopPropagation()}
          >
            <MoreVertical className="h-4 w-4" />
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent align="end">
          <DropdownMenuItem
            onClick={(e) => {
              e.stopPropagation();
              onDelete();
            }}
            className="text-destructive"
          >
            <Trash2 className="mr-2 h-4 w-4" />
            Delete
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
    </motion.div>
  );
}
