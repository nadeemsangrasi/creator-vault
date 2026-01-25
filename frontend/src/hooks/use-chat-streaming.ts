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
    streamingSessionId,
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
        let firstTokenReceived = false;
        let streamComplete = false; // Flag to track if stream is done

        while (true && !streamComplete) {
          const { done, value } = await reader.read();

          if (done) {
            break;
          }

          // Decode chunk and add to buffer
          const chunk = decoder.decode(value, { stream: true });
          buffer += chunk;

          // Process complete SSE messages
          const lines = buffer.split("\n");
          buffer = lines.pop() || ""; // Keep incomplete line in buffer

          let currentEventType: string | null = null;

          for (const line of lines) {
            if (line.startsWith("event: ")) {
              currentEventType = line.slice(7).trim();
              continue; // Event type is on separate line, wait for data
            }

            if (line.startsWith("data: ")) {
              const data = line.slice(6).trim();

              if (data === "[DONE]") {
                // Stream complete - reset streaming state
                resetStreaming();
                streamComplete = true; // Set flag to exit while loop
                break; // Break out of for loop
              }

              // Skip empty data
              if (!data) {
                continue;
              }

              try {
                // Parse as JSON (backend now sends proper JSON)
                const eventData = JSON.parse(data);

                // Combine event type with data
                const event = {
                  event: currentEventType || eventData.event || eventData.type,
                  data: eventData,
                  ...eventData, // Spread data properties for backward compatibility
                };

                // Set isStreaming to true on first token
                if (!firstTokenReceived && (event.event === "token" || event.token !== undefined)) {
                  setIsStreaming(true);
                  firstTokenReceived = true;
                }

                handleStreamEvent(event);

                // Reset event type after processing
                currentEventType = null;
              } catch (e) {
                console.error("Failed to parse SSE event:", data);
              }
            }
          }
        }
      } catch (err: any) {
        if (err.name === "AbortError") {
          // Stream cancelled by user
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
      streamingSessionId,
      isFloatingWidgetOpen,
      incrementUnreadCount,
    ]
  );

  /**
   * Handle individual stream events
   */
  const handleStreamEvent = useCallback(
    (event: any) => {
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

      switch (eventType) {
        case "message_created":
          // Message was saved to database
          const savedMessage = event.data || event;

          // If it's an assistant message, add it to the store and reset streaming
          if (savedMessage.role === "assistant") {
            const sessionId = savedMessage.session_id || streamingSessionId;
            if (sessionId) {
              // Add the complete message to the store
              addMessage(sessionId, savedMessage);

              // Wait a tick to ensure the message is rendered before clearing streaming state
              setTimeout(() => {
                resetStreaming();
              }, 50);
            }
          }
          break;

        case "token":
          // Append token to streaming message
          const token =
            event.data?.token ||
            event.data?.text ||
            event.data?.delta ||
            event.token ||
            event.text ||
            event.delta ||
            "";
          if (token) {
            appendStreamingMessage(token);
          }
          break;

        case "tool_call":
          // Tool execution started
          // Try multiple possible locations for tool name
          const toolName =
            event.data?.tool_name ||
            event.tool_name ||
            event.data?.name ||
            event.name ||
            event.data?.tool?.name ||
            event.tool?.name ||
            "unknown tool";

          setActiveToolCall({
            toolName,
            status: "pending",
            startTime: new Date(),
          });
          break;

        case "tool_result":
          // Tool execution completed
          updateToolCallStatus("success", new Date());
          setTimeout(() => setActiveToolCall(null), 2000); // Clear after 2s
          break;

        case "message":
          // Complete message received
          const messageContent = event.data?.content || event.content || "";
          if (messageContent) {
            setStreamingMessage(messageContent);
          }
          break;

        case "completion":
          // Stream completed - but DON'T reset yet
          // Wait for message_created event with the saved assistant message
          setActiveToolCall(null);
          break;

        case "stream_end":
          // Final event - ensure streaming state is reset
          setActiveToolCall(null);
          resetStreaming();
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
          // Unknown event type - silently ignore
          break;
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
