/**
 * Client wrapper for FloatingChatWidget
 * Handles authentication check and conditional rendering
 */
"use client";

import { useSession } from "@/lib/auth-client";
import { usePathname } from "next/navigation";
import { FloatingChatWidget } from "@/components/chat/floating-chat-widget";

export function FloatingChatWidgetWrapper() {
  const { data: session, isPending } = useSession();
  const pathname = usePathname();

  // Don't render widget if not authenticated or still loading
  if (isPending || !session?.user) {
    return null;
  }

  // Don't render widget on the chat page (user is already in full chat interface)
  if (pathname === "/chat") {
    return null;
  }

  return <FloatingChatWidget />;
}
