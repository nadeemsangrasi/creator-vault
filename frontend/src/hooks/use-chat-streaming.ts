/**
 * Custom hook for handling chat streaming with Server-Sent Events
 * Manages SSE connection, event parsing, and state updates
 */
import { useState, useCallback, useRef, useEffect } from "react";
import { useChatStore } from "@/lib/store/chat-store";
import { chatApi } from "@/lib/api/chat";
import type { ChatStreamRequest, ChatMessage, StreamEvent } from "@/types/chat";

interface UseChatStreamingReturn {
  sendMessage: (request: ChatStreamRequest) => Promise<void>;
  isStreaming: boolean;
  error: string | null;
  cancelStream: () => void;
}

export function useChatStreaming(): UseChatStreamingReturn {
  const [error, setError] = useState<string | null>(null);
  const abortControllerRef = useRef<AbortController | null>(null);
  const eventSourceRef = useRef<EventSource | null>(null);

  const {
    isStreaming,
    setIsStreaming,
    setStreamingMessage,
    appendStreamingMessage,
    resetStreaming,
    addMessage,
    setActiveToolCall,
    updateToolCallStatus,
    setStreamingSessionId,
    incrementUnreadCount,
    isFloatingWidgetOpen,
  } = useChatStore();

  /**
   * Cancel ongoing stream
   */
  const cancelStream = useCallback(() => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = null;
    }
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
      eventSourceRef.current = null;
    }
    resetStreaming();
  }, [resetStreaming]);

  /**
   * Send message and handle streaming response
   */
  const sendMessage = useCallback(
    async (request: ChatStreamRequest) => {
      setError(null);
      setIsStreaming(true);
      setStreamingMessage("");
      setStreamingSessionId(request.session_id || null);

      try {
        // Get streaming URL and auth token
        const streamingConfig = await chatApi.getStreamingUrl();
        if (!streamingConfig) {
          throw new Error("Failed to get streaming configuration");
        }

        const { url, token } = streamingConfig;

        // Create abort controller for cancellation
        abortControllerRef.current = new AbortController();

        // Make POST request to streaming endpoint
        const response = await fetch(url, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
          },
          body: JSON.stringify(request),
          signal: abortControllerRef.current.signal,
        });

        if (!response.ok) {
          throw new Error(`HTTP error! status: ${response.status}`);
        }

        if (!response.body) {
          throw new Error("No response body");
        }

        // Read the stream
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";

        console.log("Starting to read stream...");

        while (true) {
          const { done, value } = await reader.read();

          if (done) {
            console.log("Stream reading complete");
            break;
          }

          // Decode chunk and add to buffer
          const chunk = decoder.decode(value, { stream: true });
          console.log("Raw chunk received:", chunk);
          buffer += chunk;

          // Process complete SSE messages
          const lines = buffer.split("\n");
          buffer = lines.pop() || ""; // Keep incomplete line in buffer

          for (const line of lines) {
            console.log("Processing line:", line);

            if (line.startsWith("event: ")) {
              const eventType = line.slice(7).trim();
              console.log("Event type:", eventType);
              continue; // Event type is on separate line
            }

            if (line.startsWith("data: ")) {
              const data = line.slice(6).trim();

              if (data === "[DONE]") {
                console.log("Stream marked as DONE");
                // Stream complete
                const finalMessage = useChatStore.getState().streamingMessage;
                const sessionId = useChatStore.getState().streamingSessionId;

                console.log("Final message:", finalMessage);
                console.log("Session ID:", sessionId);

                if (finalMessage && sessionId) {
                  // Add assistant message to store
                  const assistantMessage: ChatMessage = {
                    id: crypto.randomUUID(),
                    session_id: sessionId,
                    role: "assistant",
                    content: finalMessage,
                    timestamp: new Date().toISOString(),
                  };
                  addMessage(sessionId, assistantMessage);

                  // Increment unread count if widget is closed
                  if (!isFloatingWidgetOpen) {
                    incrementUnreadCount();
                  }
                }

                resetStreaming();
                break;
              }

              // Skip empty data
              if (!data) {
                continue;
              }

              try {
                // First try parsing as proper JSON
                const event = JSON.parse(data);
                console.log("Parsed event:", event);
                handleStreamEvent(event);
              } catch (e) {
                console.error("Failed to parse as JSON:", e, "Raw data:", data);

                // Try to convert Python dict format to JSON
                // Handle both single and double quotes in values
                try {
                  // Use a more sophisticated approach: evaluate as JavaScript object literal
                  // This is safe because we control the backend
                  const sanitized = data
                    .replace(/None/g, 'null')
                    .replace(/True/g, 'true')
                    .replace(/False/g, 'false');

                  // Try parsing with Function constructor (safer than eval)
                  const event = new Function('return ' + sanitized)();
                  console.log("Parsed Python dict as object:", event);
                  handleStreamEvent(event);
                } catch (pythonError) {
                  console.error("Failed to parse as Python dict:", pythonError);

                  // Last resort: try regex extraction for token
                  if (data.includes("token")) {
                    const tokenMatch = data.match(/token['":\s]+([^'",}]+)/);
                    if (tokenMatch && tokenMatch[1]) {
                      console.log("Extracted token via regex:", tokenMatch[1]);
                      handleStreamEvent({ event: "token", data: { token: tokenMatch[1] } });
                    }
                  }
                }
              }
            }
          }
        }
      } catch (err: any) {
        if (err.name === "AbortError") {
          console.log("Stream cancelled by user");
        } else {
          console.error("Stream error:", err);
          setError(err.message || "Failed to stream message");
        }
        resetStreaming();
      } finally {
        abortControllerRef.current = null;
      }
    },
    [
      setIsStreaming,
      setStreamingMessage,
      setStreamingSessionId,
      resetStreaming,
      addMessage,
      isFloatingWidgetOpen,
      incrementUnreadCount,
    ]
  );

  /**
   * Handle individual stream events
   */
  const handleStreamEvent = useCallback(
    (event: any) => {
      console.log("Stream event received:", event);

      // Determine event type - could be in 'event', 'type', or inferred from data
      let eventType = event.event || event.type;

      // If no explicit event type, infer from the data structure
      if (!eventType) {
        if (event.token !== undefined) {
          eventType = "token";
        } else if (event.role === "user") {
          eventType = "message_created";
        } else if (event.role === "assistant") {
          eventType = "message";
        } else if (event.tool_name) {
          eventType = "tool_call";
        } else if (event.finish_reason) {
          eventType = "completion";
        }
      }

      console.log("Determined event type:", eventType);

      switch (eventType) {
        case "message_created":
          // User message was saved - skip adding again since we already added it optimistically
          console.log("User message created:", event.data || event);
          break;

        case "token":
          // Append token to streaming message
          // Token could be in event.data.token, event.token, or event itself
          const token =
            event.data?.token ||
            event.data?.text ||
            event.data?.delta ||
            event.token ||
            event.text ||
            event.delta ||
            "";
          if (token) {
            console.log("Appending token:", token);
            appendStreamingMessage(token);
          }
          break;

        case "tool_call":
          // Tool execution started
          const toolName = event.data?.tool_name || event.tool_name || "unknown";
          console.log("Tool call:", toolName);
          setActiveToolCall({
            toolName,
            status: "pending",
            startTime: new Date(),
          });
          break;

        case "tool_result":
          // Tool execution completed
          console.log("Tool result:", event.data || event);
          updateToolCallStatus("success", new Date());
          setTimeout(() => setActiveToolCall(null), 2000); // Clear after 2s
          break;

        case "message":
          // Complete message received
          const messageContent = event.data?.content || event.content || "";
          if (messageContent) {
            console.log("Setting complete message:", messageContent);
            setStreamingMessage(messageContent);
          }
          break;

        case "completion":
          // Stream completed
          console.log("Stream completed");
          setActiveToolCall(null);
          break;

        case "error":
          // Error occurred
          const errorMsg = event.data?.error || event.data?.message || event.error || event.message || "An error occurred";
          console.error("Stream error:", errorMsg);
          setError(errorMsg);
          setActiveToolCall(null);
          resetStreaming();
          break;

        default:
          console.log("Unknown or unhandled event type:", eventType, event);
      }
    },
    [
      appendStreamingMessage,
      setStreamingMessage,
      setActiveToolCall,
      updateToolCallStatus,
      addMessage,
      resetStreaming,
      setError,
    ]
  );

  /**
   * Cleanup on unmount
   */
  useEffect(() => {
    return () => {
      cancelStream();
    };
  }, [cancelStream]);

  return {
    sendMessage,
    isStreaming,
    error,
    cancelStream,
  };
}
