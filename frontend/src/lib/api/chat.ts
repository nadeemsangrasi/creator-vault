/**
 * Chat API client for backend communication
 * Handles sessions, messages, and streaming
 */
import { apiClient, ApiResponse } from "./client";
import { authClient } from "@/lib/auth-client";
import type {
  ChatSession,
  ChatMessage,
  ChatSessionCreate,
  ChatSessionUpdate,
  ChatSessionListResponse,
  ChatMessageListResponse,
  ChatStreamRequest,
} from "@/types/chat";

export const chatApi = {
  /**
   * Create a new chat session
   */
  async createSession(
    data: ChatSessionCreate
  ): Promise<ApiResponse<ChatSession>> {
    try {
      const { data: session } = await authClient.getSession();
      const userId = session?.user?.id;

      if (!userId) {
        return { error: "User not authenticated", success: false };
      }

      return apiClient.post<ChatSession>("/api/v1/chat/sessions", data);
    } catch (error) {
      return { error: "Failed to get user session", success: false };
    }
  },

  /**
   * List user's chat sessions with pagination
   */
  async listSessions(
    limit: number = 20,
    offset: number = 0,
    isActive?: boolean
  ): Promise<ApiResponse<ChatSessionListResponse>> {
    try {
      const { data: session } = await authClient.getSession();
      const userId = session?.user?.id;

      if (!userId) {
        return { error: "User not authenticated", success: false };
      }

      const params = new URLSearchParams({
        limit: limit.toString(),
        offset: offset.toString(),
      });

      if (isActive !== undefined) {
        params.append("is_active", isActive.toString());
      }

      return apiClient.get<ChatSessionListResponse>(
        `/api/v1/chat/sessions?${params.toString()}`
      );
    } catch (error) {
      return { error: "Failed to get user session", success: false };
    }
  },

  /**
   * Get a specific chat session by ID
   */
  async getSession(sessionId: string): Promise<ApiResponse<ChatSession>> {
    try {
      const { data: session } = await authClient.getSession();
      const userId = session?.user?.id;

      if (!userId) {
        return { error: "User not authenticated", success: false };
      }

      return apiClient.get<ChatSession>(`/api/v1/chat/sessions/${sessionId}`);
    } catch (error) {
      return { error: "Failed to get user session", success: false };
    }
  },

  /**
   * Update a chat session
   */
  async updateSession(
    sessionId: string,
    data: ChatSessionUpdate
  ): Promise<ApiResponse<ChatSession>> {
    try {
      const { data: session } = await authClient.getSession();
      const userId = session?.user?.id;

      if (!userId) {
        return { error: "User not authenticated", success: false };
      }

      // Use PATCH method for partial updates
      const response = await fetch(
        `${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/api/v1/chat/sessions/${sessionId}`,
        {
          method: "PATCH",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${await getAuthToken()}`,
          },
          body: JSON.stringify(data),
        }
      );

      if (!response.ok) {
        const errorData = await response.text();
        return {
          error: errorData || `HTTP error! status: ${response.status}`,
          success: false,
        };
      }

      const result = await response.json();
      return { data: result, success: true };
    } catch (error: any) {
      return {
        error: error.message || "Failed to update session",
        success: false,
      };
    }
  },

  /**
   * Delete a chat session
   */
  async deleteSession(sessionId: string): Promise<ApiResponse<void>> {
    try {
      const { data: session } = await authClient.getSession();
      const userId = session?.user?.id;

      if (!userId) {
        return { error: "User not authenticated", success: false };
      }

      return apiClient.delete(`/api/v1/chat/sessions/${sessionId}`);
    } catch (error) {
      return { error: "Failed to get user session", success: false };
    }
  },

  /**
   * Get messages for a chat session
   */
  async getMessages(
    sessionId: string,
    limit: number = 50,
    offset: number = 0
  ): Promise<ApiResponse<ChatMessageListResponse>> {
    try {
      const { data: session } = await authClient.getSession();
      const userId = session?.user?.id;

      if (!userId) {
        return { error: "User not authenticated", success: false };
      }

      const params = new URLSearchParams({
        limit: limit.toString(),
        offset: offset.toString(),
      });

      return apiClient.get<ChatMessageListResponse>(
        `/api/v1/chat/sessions/${sessionId}/messages?${params.toString()}`
      );
    } catch (error) {
      return { error: "Failed to get user session", success: false };
    }
  },

  /**
   * Get streaming endpoint URL with auth token
   * Used by the useChatStreaming hook
   */
  async getStreamingUrl(): Promise<{ url: string; token: string } | null> {
    try {
      const { data: session } = await authClient.getSession();
      if (!session?.user?.id) {
        return null;
      }

      // Get auth token
      const tokenResponse = await fetch("/api/auth/token", {
        method: "POST",
        credentials: "include",
      });

      if (!tokenResponse.ok) {
        console.error("Failed to get auth token");
        return null;
      }

      const tokenData = await tokenResponse.json();
      const baseUrl =
        process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

      return {
        url: `${baseUrl}/api/v1/chat/stream`,
        token: tokenData.access_token,
      };
    } catch (error) {
      console.error("Error getting streaming URL:", error);
      return null;
    }
  },
};

/**
 * Helper function to get auth token
 */
async function getAuthToken(): Promise<string | null> {
  try {
    const response = await fetch("/api/auth/token", {
      method: "POST",
      credentials: "include",
    });

    if (response.ok) {
      const data = await response.json();
      return data.access_token;
    }
  } catch (error) {
    console.error("Error getting auth token:", error);
  }
  return null;
}
