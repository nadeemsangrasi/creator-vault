# Quickstart Guide: Chatbot Frontend Architecture

## Overview
This guide provides a quick introduction to implementing the chatbot frontend architecture for CreatorVault, covering the main components and their integration.

## Prerequisites
- Node.js 18+ with npm
- Next.js 16 installed
- TypeScript with strict mode enabled
- Tailwind CSS 4.x configured
- Access to CreatorVault backend API
- Better Auth configured for authentication

## Setup Steps

### 1. Install Dependencies
```bash
npm install next@latest react@latest react-dom@latest
npm install typescript @types/react @types/node @types/react-dom
npm install tailwindcss postcss autoprefixer
npm install framer-motion lucide-react
npm install zustand react-query
```

### 2. Create Chat Components
Create the core chat components in your component library:

```bash
# Create component directories
mkdir -p src/components/chat
mkdir -p src/components/ui
```

### 3. Implement Core Components

#### Chat Interface Component
```tsx
// src/components/chat/chat-interface.tsx
import { useState } from 'react';
import { MessageDisplay } from './message-display';
import { InputComposer } from './input-composer';
import { SessionSidebar } from './session-sidebar';
import { cn } from '@/lib/utils';

interface ChatInterfaceProps {
  sessionId?: string;
  className?: string;
}

export function ChatInterface({ sessionId, className }: ChatInterfaceProps) {
  const [isSidebarOpen, setIsSidebarOpen] = useState(true);

  return (
    <div className={cn("flex h-screen bg-background", className)}>
      <SessionSidebar
        isOpen={isSidebarOpen}
        onToggle={() => setIsSidebarOpen(!isSidebarOpen)}
      />

      <div className="flex-1 flex flex-col">
        <div className="flex-1 overflow-y-auto p-4">
          <MessageDisplay sessionId={sessionId} />
        </div>

        <div className="border-t p-4">
          <InputComposer sessionId={sessionId} />
        </div>
      </div>
    </div>
  );
}
```

#### Floating Chat Widget
```tsx
// src/components/chat/floating-chat-widget.tsx
import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { MessageCircle, X, Send } from 'lucide-react';
import { cn } from '@/lib/utils';

interface FloatingChatWidgetProps {
  userId: string;
}

export function FloatingChatWidget({ userId }: FloatingChatWidgetProps) {
  const [isOpen, setIsOpen] = useState(false);
  const [message, setMessage] = useState('');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    // Send message logic here
    setMessage('');
  };

  return (
    <div className="fixed bottom-6 right-6 z-50">
      <AnimatePresence>
        {!isOpen ? (
          <motion.button
            onClick={() => setIsOpen(true)}
            className="bg-primary text-primary-foreground rounded-full w-14 h-14 shadow-lg flex items-center justify-center hover:bg-primary/90 transition-colors"
            initial={{ scale: 0 }}
            animate={{ scale: 1 }}
            exit={{ scale: 0 }}
          >
            <MessageCircle className="w-6 h-6" />
          </motion.button>
        ) : (
          <motion.div
            className="w-80 h-96 bg-background border rounded-lg shadow-lg flex flex-col"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 20 }}
          >
            <div className="p-3 border-b flex justify-between items-center">
              <h3 className="font-medium">Chat Assistant</h3>
              <button
                onClick={() => setIsOpen(false)}
                className="text-muted-foreground hover:text-foreground"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="flex-1 overflow-y-auto p-3">
              {/* Messages would go here */}
              <div className="text-sm text-muted-foreground">
                Start a conversation with our AI assistant
              </div>
            </div>

            <form onSubmit={handleSubmit} className="p-3 border-t">
              <div className="flex gap-2">
                <input
                  type="text"
                  value={message}
                  onChange={(e) => setMessage(e.target.value)}
                  placeholder="Type your message..."
                  className="flex-1 border rounded px-3 py-1 text-sm"
                />
                <button
                  type="submit"
                  className="bg-primary text-primary-foreground rounded px-3 py-1"
                >
                  <Send className="w-4 h-4" />
                </button>
              </div>
            </form>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
```

### 4. Set Up State Management
```tsx
// src/store/chat-store.ts
import { create } from 'zustand';

interface ChatState {
  currentSessionId: string | null;
  isStreaming: boolean;
  streamingMessage: string;
  sessions: ChatSession[];
  messages: ChatMessage[];
  isFloatingWidgetOpen: boolean;
  unreadCount: number;
  activeToolCall: {
    toolName: string;
    status: 'loading' | 'success' | 'error' | 'cancelled';
    startTime: Date;
    endTime?: Date;
  } | null;

  setCurrentSession: (sessionId: string) => void;
  setIsStreaming: (isStreaming: boolean) => void;
  setStreamingMessage: (message: string) => void;
  addMessage: (message: ChatMessage) => void;
  setIsFloatingWidgetOpen: (isOpen: boolean) => void;
  incrementUnreadCount: () => void;
  clearUnreadCount: () => void;
  setActiveToolCall: (toolCall: typeof activeToolCall) => void;
}

export const useChatStore = create<ChatState>((set, get) => ({
  currentSessionId: null,
  isStreaming: false,
  streamingMessage: "",
  sessions: [],
  messages: [],
  isFloatingWidgetOpen: false,
  unreadCount: 0,
  activeToolCall: null,

  setCurrentSession: (sessionId) => set({ currentSessionId: sessionId }),
  setIsStreaming: (isStreaming) => set({ isStreaming }),
  setStreamingMessage: (message) => set({ streamingMessage: message }),
  addMessage: (message) => set((state) => ({
    messages: [...state.messages, message]
  })),
  setIsFloatingWidgetOpen: (isOpen) => set({ isFloatingWidgetOpen: isOpen }),
  incrementUnreadCount: () => set(state => ({
    unreadCount: state.unreadCount + 1
  })),
  clearUnreadCount: () => set({ unreadCount: 0 }),
  setActiveToolCall: (toolCall) => set({ activeToolCall: toolCall }),
}));
```

### 5. Create API Hooks
```tsx
// src/hooks/use-chat-streaming.ts
import { useState, useCallback } from 'react';
import { useChatStore } from '@/store/chat-store';

export function useChatStreaming() {
  const [error, setError] = useState<string | null>(null);
  const { isStreaming, setIsStreaming, setStreamingMessage, addMessage } = useChatStore();
  const abortControllerRef = useRef<AbortController | null>(null);

  const sendMessage = useCallback(async (message: string, sessionId: string) => {
    setIsStreaming(true);
    setError(null);

    abortControllerRef.current = new AbortController();

    try {
      const response = await fetch('/api/v1/chat/messages/stream', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${getAuthToken()}`,
        },
        body: JSON.stringify({
          session_id: sessionId,
          messages: [{ role: 'user', content: message }],
        }),
        signal: abortControllerRef.current.signal,
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      if (response.body) {
        const reader = response.body.getReader();
        const decoder = new TextDecoder();

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          const chunk = decoder.decode(value);
          const lines = chunk.split('\n');

          for (const line of lines) {
            if (line.startsWith('data: ')) {
              const data = line.slice(6);
              if (data === '[DONE]') {
                setIsStreaming(false);
                break;
              }

              try {
                const event = JSON.parse(data);
                handleStreamEvent(event);
              } catch (e) {
                console.error('Failed to parse stream event:', e);
              }
            }
          }
        }
      }
    } catch (err) {
      if (err instanceof Error && err.name !== 'AbortError') {
        setError(err.message);
        setIsStreaming(false);
      }
    }
  }, [setIsStreaming, setStreamingMessage, addMessage]);

  useEffect(() => {
    return () => {
      if (abortControllerRef.current) {
        abortControllerRef.current.abort();
      }
    };
  }, []);

  return { sendMessage, error, isStreaming };
}
```

### 6. Integrate into Layout
Add the floating chat widget to your main layout:

```tsx
// src/app/layout.tsx
import { FloatingChatWidget } from '@/components/chat/floating-chat-widget';
import { getUserFromSession } from '@/lib/auth';

export default async function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const user = await getUserFromSession();

  return (
    <html lang="en">
      <body className={inter.className}>
        <main>{children}</main>
        {user && (
          <FloatingChatWidget userId={user.id} />
        )}
      </body>
    </html>
  );
}
```

### 7. Create Chat Page
```tsx
// src/app/chat/page.tsx
import { ChatInterface } from '@/components/chat/chat-interface';

export default function ChatPage() {
  return (
    <div className="container mx-auto">
      <ChatInterface />
    </div>
  );
}
```

## Running the Application
1. Start your development server: `npm run dev`
2. Navigate to `/chat` to access the main chat interface
3. The floating chat widget will be available on all pages when authenticated

## Key Features Implemented
- Modern chat interface with sidebar for history management
- Real-time message streaming with Server-Sent Events
- Floating chat widget available on all pages
- MCP tool call visibility with loading indicators
- Theme consistency with existing CreatorVault design
- Authentication using existing Better Auth system
- Responsive design for all screen sizes

## Next Steps
1. Implement MCP tool integration
2. Add advanced chat history management
3. Customize theme to match CreatorVault branding
4. Add comprehensive error handling
5. Implement accessibility features