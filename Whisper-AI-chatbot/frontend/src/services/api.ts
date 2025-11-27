import type { RecommendedAction } from "@/store/slices/conversationSlice";

// Get backend URL from multiple sources (build-time, runtime config, or fallback)
const getBackendUrl = () => {
  // First try build-time environment variable
  if (import.meta.env.VITE_BACKEND_URL && import.meta.env.VITE_BACKEND_URL !== "http://localhost:8000") {
    return import.meta.env.VITE_BACKEND_URL;
  }
  
  // Then try runtime config (set by docker-entrypoint.sh)
  if (typeof window !== 'undefined' && (window as any).APP_CONFIG?.BACKEND_URL) {
    return (window as any).APP_CONFIG.BACKEND_URL;
  }
  
  // Fallback to localhost for development
  return "http://localhost:8000";
};

const API_BASE_URL = getBackendUrl();

// Export backend URL for use in other components
export { API_BASE_URL, getBackendUrl };

// Get WebSocket URL by converting HTTP backend URL to WebSocket protocol
export const getWebSocketUrl = (path: string = "/ws/agent"): string => {
  const backendUrl = getBackendUrl();

  // Convert http:// to ws:// and https:// to wss://
  const wsUrl = backendUrl
    .replace(/^http:\/\//, "ws://")
    .replace(/^https:\/\//, "wss://");

  // Append the path
  return `${wsUrl}${path}`;
};

export interface ConversationMessage {
  role: string; // "customer" or "agent"
  content: string;
}

export interface ChatRequest {
  conversation: ConversationMessage[];
  conversation_id: string;
  model_provider: string; // Single provider: "anthropic", "groq", or "openai"
}

export interface AnthropicUsage {
  inputTokens: number;
  outputTokens: number;
  totalTokens: number;
}

export interface GroqUsage {
  prompt_tokens: number;
  completion_tokens: number;
  total_tokens: number;
}

export interface EmotionDetection {
  detected_emotion: string;
  intensity: string; // "low", "medium", or "high"
}
export interface ChatResponse {
  conversation_id: string;
  timestamp: string;
  model: string; // The model that was used
  response: string; // The AI assistant's response
  usage: Record<string, any>; // Token usage information
  latency_ms: number; // Response latency in milliseconds
  keywords?: string[]; // Detected keywords
  conversation_summary?: string; // Conversation summary
  intent?: string; // Primary intent in 3 words or less
  emotions?: EmotionDetection[]; // Detected customer emotions with intensity
  recommended_actions?: RecommendedAction[]; // Recommended actions for the agent
}

export class ChatAPI {
  private static async makeRequest<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<T> {
    const url = `${API_BASE_URL}${endpoint}`;

    const defaultOptions: RequestInit = {
      headers: {
        "Content-Type": "application/json",
        ...options.headers,
      },
    };

    const response = await fetch(url, { ...defaultOptions, ...options });

    if (!response.ok) {
      const errorText = await response.text();
      throw new Error(`API request failed: ${response.status} ${errorText}`);
    }

    return response.json();
  }

  static async sendMessage(request: ChatRequest): Promise<ChatResponse> {
    return this.makeRequest<ChatResponse>("/api/v1/chat", {
      method: "POST",
      body: JSON.stringify(request),
    });
  }

  static async getChatHistory(conversationId: string) {
    return this.makeRequest(`/api/v1/chat/history/${conversationId}`);
  }

  static async healthCheck() {
    return this.makeRequest("/api/v1/health");
  }
}
