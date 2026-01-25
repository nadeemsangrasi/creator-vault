/**
 * Chat page - Main chat interface route
 * Accessible at /chat for authenticated users
 */
"use client";

import { ChatInterface } from "@/components/chat/chat-interface";
import { useSession } from "@/lib/auth-client";
import { Loader2 } from "lucide-react";

export default function ChatPage() {
  const { data: session, isPending } = useSession();

  // Show loading UI while checking authentication or loading initial data
  if (isPending) {
    return (
      <div className="flex h-full w-full items-center justify-center">
        <div className="flex flex-col items-center gap-4">
          <Loader2 className="h-12 w-12 animate-spin text-primary" />
          <div className="text-center">
            <p className="text-lg font-medium">Loading chat...</p>
            <p className="text-sm text-muted-foreground">Please wait</p>
          </div>
        </div>
      </div>
    );
  }

  // If not authenticated, this shouldn't happen (protected route)
  // but handle it gracefully
  if (!session?.user) {
    return (
      <div className="flex h-full w-full items-center justify-center">
        <div className="text-center">
          <p className="text-lg font-medium">Authentication required</p>
          <p className="text-sm text-muted-foreground">Redirecting...</p>
        </div>
      </div>
    );
  }

  return <ChatInterface />;
}
