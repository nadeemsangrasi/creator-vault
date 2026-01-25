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
      // Don't set isStreaming yet - wait for first token
      // This allows the "Thinking..." indicator to show
      setStreamingMessage("");
      setStreamingSessionId(request.session_id || null);

      console.log("🎬 Stream starting for session:", request.session_id);
      console.log("📊 Initial state - isStreaming:", false, "streamingSessionId:", request.session_id);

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

        console.log("Starting to read stream...");

        while (true && !streamComplete) {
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
                console.log("🏁 Stream marked as DONE");
                console.log("📊 Before reset - isStreaming:", useChatStore.getState().isStreaming);
                console.log("📊 Before reset - streamingMessage:", useChatStore.getState().streamingMessage);
                console.log("📊 Before reset - streamingSessionId:", useChatStore.getState().streamingSessionId);

                // Stream complete - reset streaming state
                resetStreaming();

                console.log("📊 After reset - isStreaming:", useChatStore.getState().isStreaming);
                console.log("📊 After reset - streamingMessage:", useChatStore.getState().streamingMessage);
                console.log("📊 After reset - streamingSessionId:", useChatStore.getState().streamingSessionId);

                streamComplete = true; // Set flag to exit while loop
                break; // Break out of for loop
              }

              // Skip empty data
              if (!data) {
                continue;
              }

              try {
                // Parse as JSON (backend now sends proper JSON)
                const event = JSON.parse(data);
                console.log("Parsed event:", event);

                // Set isStreaming to true on first token
                if (!firstTokenReceived && (event.event === "token" || event.token !== undefined)) {
                  console.log("🎯 First token received! Setting isStreaming=true");
                  setIsStreaming(true);
                  firstTokenReceived = true;
                  console.log("📊 State after first token - isStreaming:", true, "streamingSessionId:", request.session_id);
                }

                handleStreamEvent(event);
              } catch (e) {
                console.error("Failed to parse JSON:", e, "Raw data:", data);
                // Log error but don't crash - skip this event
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
          // Message was saved to database
          const savedMessage = event.data || event;
          console.log("Message created:", savedMessage);

          // If it's an assistant message, add it to the store and reset streaming
          if (savedMessage.role === "assistant") {
            console.log("Assistant message saved, resetting streaming state");
            const sessionId = savedMessage.session_id || streamingSessionId;
            if (sessionId) {
              // Add the complete message to the store
              addMessage(sessionId, savedMessage);
            }
            // Reset streaming state since message is now saved
            resetStreaming();
          }
          // User messages are already added optimistically, so skip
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
          // Stream completed - but don't reset yet, wait for message_created event
          console.log("Stream completion event received");
          setActiveToolCall(null);
          break;

        case "stream_end":
          // Final event - ensure streaming state is reset
          console.log("🏁 Stream end event received, ensuring streaming is reset");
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
