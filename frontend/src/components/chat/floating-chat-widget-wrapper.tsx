/**
 * Client wrapper for FloatingChatWidget
 * Handles authentication check and conditional rendering
 */
"use client";

import { useSession } from "@/lib/auth-client";
import { FloatingChatWidget } from "@/components/chat/floating-chat-widget";

export function FloatingChatWidgetWrapper() {
  const { data: session, isPending } = useSession();

  // Don't render widget if not authenticated or still loading
  if (isPending || !session?.user) {
    return null;
  }

  return <FloatingChatWidget />;
}
