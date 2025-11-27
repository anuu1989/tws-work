import React, {
  createContext,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { useAppDispatch, useAppSelector } from "@/store/hooks";
import {
  initializeConversation,
  resetConversation,
  addMessageToHistory,
  clearEmotions,
  receiveAnalysisFromWebSocket,
  type RecommendedAction,
} from "@/store/slices/conversationSlice";
import {
  clearKeywords,
  addKeywords,
  type KeywordData,
} from "@/store/slices/keywordsSlice";
import { showFees, resetFees } from "@/store/slices/feeSlice";
import { useSettings } from "./SettingsContext";
import { getWebSocketUrl } from "@/services/api";

export interface WebSocketMessage {
  type:
    | "inbound_call"
    | "call_status"
    | "speaker_activity"
    | "transcription"
    | "transcription_queued"
    | "transcription_cancelled"
    | "analysis"
    | "ping"
    | "pong";
  conference_name?: string;
  customer_from?: string;
  status?: string;
  call_sid?: string;
  speaker?: "customer" | "agent";
  text?: string;
  timestamp?: number;
  transcription_id?: string;
  conference_id?: string;
  conversation_id?: string;
  // Analysis fields
  model?: string;
  keywords?: any[]; // Can be string[] (old format) or KeywordData[] (new format with confidence)
  emotions?: Array<{ detected_emotion: string; intensity: string }>;
  sentiment?: { urgency: number; anxiety: number; cooperation: number };
  intent?: string;
  conversation_summary?: string;
  recommended_actions?: RecommendedAction[];
  latency_ms?: number;
}

export interface SpeakerActivity {
  id: string;
  speaker: "customer" | "agent";
  timestamp: Date;
  text?: string; // Transcription text
  isLoading?: boolean; // Loading state while waiting for transcription
}

interface WebSocketContextType {
  isConnected: boolean;
  callState: "idle" | "ringing" | "active" | "ended";
  incomingCallInfo: { conferenceName: string; from: string } | null;
  speakerActivities: SpeakerActivity[];
  currentSpeaker: "customer" | "agent" | null;
  // Expose setCallState so components can update the global state
  setCallState: React.Dispatch<
    React.SetStateAction<"idle" | "ringing" | "active" | "ended">
  >;
  // Send provider update to backend
  sendProviderUpdate: (_provider: string) => void;
  // End call function
  handleEndCall: () => void;
}

const WebSocketContext = createContext<WebSocketContextType | undefined>(
  undefined
);

export const WebSocketProvider: React.FC<{ children: ReactNode }> = ({
  children,
}) => {
  const [isConnected, setIsConnected] = useState(false);
  const [callState, setCallState] = useState<
    "idle" | "ringing" | "active" | "ended"
  >("idle");
  const [incomingCallInfo, setIncomingCallInfo] = useState<{
    conferenceName: string;
    from: string;
  } | null>(null);
  const [speakerActivities, setSpeakerActivities] = useState<SpeakerActivity[]>(
    []
  );
  const [currentSpeaker, setCurrentSpeaker] = useState<
    "customer" | "agent" | null
  >(null);
  const ws = useRef<WebSocket | null>(null);

  // Redux hooks
  const dispatch = useAppDispatch();
  const conversationId = useAppSelector(
    (state) => state.conversation.conversationId
  );
  const selectedDomain = useAppSelector((state) => state.domain.selectedDomain);
  const { selectedModel } = useSettings();

  // Initialize conversation on mount
  useEffect(() => {
    dispatch(initializeConversation());
  }, [dispatch]);

  useEffect(() => {
    const connect = () => {
      // Close existing connection if any
      if (ws.current) {
        ws.current.close();
      }

      const wsUrl = getWebSocketUrl("/ws/agent");

      console.log("WebSocketProvider: Connecting to", wsUrl);
      ws.current = new WebSocket(wsUrl);

      ws.current.onopen = () => {
        console.log("WebSocketProvider: Connected successfully");
        setIsConnected(true);

        // Send selected domain configuration to backend
        if (
          ws.current &&
          ws.current.readyState === WebSocket.OPEN &&
          selectedDomain
        ) {
          console.log(`Sending domain to backend: ${selectedDomain}`);
          ws.current.send(
            JSON.stringify({
              type: "set_domain",
              domain: selectedDomain,
            })
          );
        }
      };

      ws.current.onclose = () => {
        setIsConnected(false);
      };

      ws.current.onerror = (error) => {
        console.error("WebSocketProvider Error:", error);
        setIsConnected(false);
      };

      ws.current.onmessage = (event) => {
        try {
          const message: WebSocketMessage = JSON.parse(event.data);

          switch (message.type) {
            case "inbound_call":
              if (message.conference_name && message.customer_from) {
                setIncomingCallInfo({
                  conferenceName: message.conference_name,
                  from: message.customer_from,
                });
                setCallState("ringing");

                // Reset for NEW call: Clear transcripts, keywords, emotions, fees
                // Use conference_name as conversationId to match backend
                setSpeakerActivities([]);
                dispatch(resetConversation()); // Generates new UUID (will be replaced below)
                dispatch(clearKeywords());
                dispatch(clearEmotions());
                dispatch(resetFees());

                // Initialize conversation with conference_name as ID (matches backend's call_sid)
                dispatch(initializeConversation(message.conference_name));
              }
              break;
            case "call_status":
              if (message.status === "call_active") {
                setCallState("active");
              } else if (message.status === "call_ended") {
                setCallState("ended");
                setIncomingCallInfo(null);
                // DON'T reset analysis on call end - keep it visible until next call
              } else if (message.status === "call_rejected") {
                setCallState("idle");
                setIncomingCallInfo(null);
              }
              break;
            case "speaker_activity":
              if (message.speaker) {
                // ONLY update top indicator (don't create bubbles here)
                // Bubbles are created by transcription_queued message
                setCurrentSpeaker(message.speaker as "customer" | "agent");
                setTimeout(() => setCurrentSpeaker(null), 2000);
              }
              break;
            case "transcription_queued":
              if (message.speaker && message.transcription_id) {
                // Create a loading bubble with a unique ID
                const loadingActivity: SpeakerActivity = {
                  id: message.transcription_id,
                  speaker: message.speaker as "customer" | "agent",
                  timestamp: new Date(),
                  isLoading: true,
                };
                setSpeakerActivities((prev) => [...prev, loadingActivity]);
              }
              break;
            case "transcription_cancelled":
              if (message.transcription_id) {
                // Remove the loading bubble (silence was detected)
                setSpeakerActivities((prev) => {
                  const filtered = prev.filter(
                    (activity) => activity.id !== message.transcription_id
                  );
                  return filtered;
                });
              }
              break;
            case "transcription":
              if (message.speaker && message.text && message.transcription_id) {
                // Find the loading activity by ID and update it
                setSpeakerActivities((prev) => {
                  const updatedActivities = [...prev];

                  // Search for the activity with matching ID
                  for (let i = 0; i < updatedActivities.length; i++) {
                    if (updatedActivities[i].id === message.transcription_id) {
                      // Update this loading activity with transcription text
                      updatedActivities[i] = {
                        ...updatedActivities[i],
                        text: message.text,
                        isLoading: false,
                      };

                      return updatedActivities;
                    }
                  }

                  // If no loading activity found (shouldn't happen), create a new one
                  console.warn(
                    `⚠️  No loading activity found with ID ${message.transcription_id}, creating new activity`
                  );

                  return [
                    ...updatedActivities,
                    {
                      id:
                        message.transcription_id ||
                        `${message.speaker}-${Date.now()}`,
                      speaker: message.speaker as "customer" | "agent",
                      timestamp: new Date(),
                      text: message.text || "",
                      isLoading: false,
                    },
                  ];
                });

                // Add transcription to conversation history
                // Analysis will come via separate WebSocket message from backend
                if (message.text && message.speaker) {
                  console.log("🆔 Conversation Text:", message.text);
                  const newMessage = {
                    content: message.text,
                    role: message.speaker as "customer" | "agent",
                  };
                  dispatch(addMessageToHistory(newMessage));

                  // This is a simple logic to show fee history component.
                  // Use word boundary regex to match only whole words
                  const text = message.text.toLowerCase();
                  const feeKeywords = ["fee", "fees"];

                  const hasFeesKeyword = feeKeywords.some((keyword) => {
                    // Use word boundary \b to match only complete words
                    const regex = new RegExp(`\\b${keyword}\\b`, "i");
                    return regex.test(text);
                  });

                  if (hasFeesKeyword) {
                    console.log("Fees keyword detected, showing fee history");
                    dispatch(showFees());
                  }
                }
              }
              break;
            case "analysis":
              // NEW: Handle analysis results from backend
              console.log("\n" + "=".repeat(80));
              console.log("📊 CONVERSATION ANALYSIS RECEIVED");
              console.log("=".repeat(80));
              console.log("🆔 Conversation ID:", message.conversation_id);
              console.log("🤖 Model:", message.model || "unknown");
              console.log("⏱️  Timestamp:", new Date().toISOString());

              if (message.conversation_id === conversationId) {
                console.log("✅ IDs Match - Processing Analysis\n");

                // Log Keywords
                console.log("🏷️  KEYWORDS:");
                if (message.keywords && message.keywords.length > 0) {
                  message.keywords.forEach((kw: any, idx: number) => {
                    if (typeof kw === "string") {
                      console.log(`   ${idx + 1}. "${kw}"`);
                    } else {
                      console.log(
                        `   ${idx + 1}. "${kw.keyword}" (${
                          kw.category || "general"
                        }, confidence: ${kw.confidence || "N/A"})`
                      );
                    }
                  });
                } else {
                  console.log("   (none detected)");
                }

                // Log Intent
                console.log("\n💭 INTENT:");
                console.log(`   ${message.intent || "(not detected)"}`);

                // Log Conversation Summary
                console.log("\n📝 CONVERSATION SUMMARY:");
                console.log(`   ${message.conversation_summary || "(none)"}`);

                // Log Emotions
                console.log("\n😊 EMOTIONS:");
                if (message.emotions && message.emotions.length > 0) {
                  message.emotions.forEach((emotion: any, idx: number) => {
                    console.log(
                      `   ${idx + 1}. ${emotion.detected_emotion} (intensity: ${
                        emotion.intensity
                      })`
                    );
                  });
                } else {
                  console.log("   (none detected)");
                }

                // Log Sentiment
                console.log("\n📈 SENTIMENT ANALYSIS:");
                if (message.sentiment) {
                  console.log(`   Urgency:     ${message.sentiment.urgency}%`);
                  console.log(`   Anxiety:     ${message.sentiment.anxiety}%`);
                  console.log(
                    `   Cooperation: ${message.sentiment.cooperation}%`
                  );
                } else {
                  console.log("   (not available)");
                }

                // Log Recommended Actions
                console.log("\n✅ RECOMMENDED ACTIONS:");
                if (
                  message.recommended_actions &&
                  message.recommended_actions.length > 0
                ) {
                  message.recommended_actions.forEach(
                    (action: any, idx: number) => {
                      if (typeof action === "string") {
                        console.log(`   ${idx + 1}. ${action}`);
                      } else {
                        const status = action.is_completed_by_agent
                          ? "✓ COMPLETED"
                          : "○ PENDING";
                        console.log(
                          `   ${idx + 1}. [${status}] ${action.action}`
                        );
                      }
                    }
                  );
                } else {
                  console.log("   (none)");
                }

                console.log("=".repeat(80) + "\n");

                // Process keywords
                if (message.keywords && message.keywords.length > 0) {
                  // Keywords now come with confidence and category from backend
                  const keywordsToAdd: KeywordData[] = message.keywords.map(
                    (kw: any) => {
                      // Handle both old format (string) and new format (object)
                      if (typeof kw === "string") {
                        // Backward compatibility: old format
                        return {
                          keyword: kw,
                          category: `${message.model || "ai"}-extracted`,
                          confidence: 0.9,
                        };
                      } else {
                        // New format with confidence from backend
                        return {
                          keyword: kw.keyword,
                          category:
                            kw.category || `${message.model || "ai"}-extracted`,
                          confidence: kw.confidence || 0.5,
                        };
                      }
                    }
                  );
                  dispatch(addKeywords(keywordsToAdd));
                }

                // Backend handles smart merge and ordering
                // Frontend just limits to 6 for display (backend already sends max 6)
                const recommendations = message.recommended_actions || [];
                const finalRecommendations = recommendations.slice(0, 6);

                if (recommendations.length > 6) {
                  console.log(
                    `⚠️ Received ${recommendations.length} recommendations, limiting to 6 for display`
                  );
                }

                // Dispatch analysis to conversation slice for emotions and sentiment
                dispatch(
                  receiveAnalysisFromWebSocket({
                    keywords: message.keywords || [],
                    emotions: message.emotions || [],
                    sentiment: message.sentiment,
                    intent: message.intent,
                    conversationSummary: message.conversation_summary,
                    recommendedActions: finalRecommendations,
                    model: message.model || "unknown",
                  })
                );
              } else {
                console.warn("⚠️  IDs don't match - ignoring analysis");
              }
              break;
            case "ping":
              // Respond to ping to keep connection alive
              if (ws.current?.readyState === WebSocket.OPEN) {
                ws.current.send(JSON.stringify({ type: "pong" }));
              }
              break;
            default:
              break;
          }
        } catch (error) {
          console.error("WebSocketProvider: Error parsing message:", error);
        }
      };
    };

    connect();

    return () => {
      console.log("WebSocketProvider: Cleaning up connection");
      if (ws.current) {
        ws.current.close(1000, "Component unmounting");
        ws.current = null;
      }
    };
  }, [dispatch, conversationId, selectedModel, selectedDomain]);

  const sendProviderUpdate = (provider: string) => {
    if (ws.current && ws.current.readyState === WebSocket.OPEN) {
      console.log(`Sending provider update to backend: ${provider}`);
      ws.current.send(
        JSON.stringify({
          type: "set_provider",
          provider: provider,
        })
      );
    } else {
      console.warn("WebSocket not connected, cannot send provider update");
    }
  };

  const handleEndCall = () => {
    console.log("WebSocketProvider: handleEndCall called");

    // Send end call message to backend via WebSocket
    if (ws.current && ws.current.readyState === WebSocket.OPEN) {
      const message: any = {
        type: "end_call",
      };

      // Include conference name if available
      if (incomingCallInfo?.conferenceName) {
        message.conference_name = incomingCallInfo.conferenceName;
        console.log(
          `✅ Sending end_call for conference: ${incomingCallInfo.conferenceName}`
        );
      } else {
        console.log(
          "⚠️ Sending end_call without conference_name (backend will find active conference)"
        );
      }

      console.log("📤 Sending WebSocket message:", JSON.stringify(message));
      ws.current.send(JSON.stringify(message));
    } else {
      console.error("❌ WebSocket not open! x send end_call");
    }
    // Update local state
    setCallState("ended");
  };

  const value = useMemo(
    () => ({
      isConnected,
      callState,
      incomingCallInfo,
      speakerActivities,
      currentSpeaker,
      setCallState,
      sendProviderUpdate,
      handleEndCall,
    }),
    [
      isConnected,
      callState,
      incomingCallInfo,
      speakerActivities,
      currentSpeaker,
    ]
  );

  return (
    <WebSocketContext.Provider value={value}>
      {children}
    </WebSocketContext.Provider>
  );
};

export const useWebSocket = (): WebSocketContextType => {
  const context = useContext(WebSocketContext);
  if (context === undefined) {
    throw new Error("useWebSocket must be used within a WebSocketProvider");
  }
  return context;
};
