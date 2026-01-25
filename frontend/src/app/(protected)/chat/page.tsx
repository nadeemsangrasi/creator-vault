/**
 * Chat page - Main chat interface route
 * Accessible at /chat for authenticated users
 */
import { ChatInterface } from "@/components/chat/chat-interface";

export const metadata = {
  title: "Chat | CreatorVault",
  description: "AI-powered chat assistant for content ideation",
};

export default function ChatPage() {
  return (
    <div className="h-[calc(100vh-8rem)]">
      <ChatInterface />
    </div>
  );
}
