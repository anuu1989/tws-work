import { createSlice } from "@reduxjs/toolkit";
import type { PayloadAction } from "@reduxjs/toolkit";
import { v4 as uuidv4 } from "uuid";

export interface ConversationMessage {
  content: string;
  role: "customer" | "agent";
}

export interface EmotionData {
  detected_emotion: string;
  intensity: string; // "low", "very low" "medium", "high", "very high", "critical"
}

export interface SentimentData {
  urgency: number;
  anxiety: number;
  cooperation: number;
}

export interface RecommendedAction {
  action: string;
  is_completed_by_agent: boolean;
}

interface ConversationState {
  conversationId: string;
  conversationHistory: ConversationMessage[];
  isAnalysisVisible: boolean;
  emotions: EmotionData[];
  sentimentData: SentimentData | null;
  recommendedActions: RecommendedAction[];
}

const initialState: ConversationState = {
  conversationId: "",
  conversationHistory: [],
  isAnalysisVisible: false,
  emotions: [],
  sentimentData: null,
  recommendedActions: [],
};

const conversationSlice = createSlice({
  name: "conversation",
  initialState,
  reducers: {
    initializeConversation: (
      state,
      action: PayloadAction<string | undefined>
    ) => {
      // Use provided ID (from call) or generate new UUID
      state.conversationId = action.payload || uuidv4();
      state.conversationHistory = [];
      state.isAnalysisVisible = false;
      state.emotions = [];
      state.sentimentData = null;
      console.log("Initialized conversation with ID:", state.conversationId);
    },
    resetConversation: (state) => {
      const newId = uuidv4();
      state.conversationId = newId;
      state.conversationHistory = [];
      // Reset analysis visibility and data for new call
      state.isAnalysisVisible = false;
      state.emotions = [];
      state.sentimentData = null;
      state.recommendedActions = [];
      console.log("Reset conversation with new ID:", newId);
    },
    addMessageToHistory: (
      state,
      action: PayloadAction<{ content: string; role: "customer" | "agent" }>
    ) => {
      state.conversationHistory.push(action.payload);
    },
    setAnalysisVisible: (state, action: PayloadAction<boolean>) => {
      state.isAnalysisVisible = action.payload;
    },
    clearEmotions: (state) => {
      state.emotions = [];
    },
    receiveAnalysisFromWebSocket: (
      state,
      action: PayloadAction<{
        keywords: string[];
        emotions: EmotionData[];
        sentiment?: SentimentData;
        intent?: string;
        conversationSummary?: string;
        recommendedActions: RecommendedAction[];
        model: string;
      }>
    ) => {
      console.log("📊 Processing analysis from WebSocket:", action.payload);

      // Show analysis panel if we have keywords or emotions
      if (
        action.payload.keywords.length > 0 ||
        action.payload.emotions.length > 0
      ) {
        state.isAnalysisVisible = true;
      }

      // Update sentiment data if provided
      if (action.payload.sentiment) {
        state.sentimentData = action.payload.sentiment;
        console.log("📊 Updated sentiment data:", state.sentimentData);
      }

      // Update recommended actions with accumulation and sticky completion
      if (action.payload.recommendedActions) {
        const newActions = action.payload.recommendedActions;
        const existingActions = state.recommendedActions;

        // Create a map of existing actions for easy lookup
        const existingMap = new Map(
          existingActions.map((a) => [a.action, a])
        );

        // Process new actions: update existing or add new
        newActions.forEach((newAction) => {
          const existing = existingMap.get(newAction.action);
          
          if (existing) {
            // Update existing: Keep true if ever completed (sticky)
            existing.is_completed_by_agent =
              existing.is_completed_by_agent || newAction.is_completed_by_agent;
          } else {
            // Add new action
            existingMap.set(newAction.action, { ...newAction });
          }
        });

        // Convert map back to array, limit to 6 actions
        // Priority: completed first, then order of appearance
        const allActions = Array.from(existingMap.values());
        const completed = allActions.filter((a) => a.is_completed_by_agent);
        const pending = allActions.filter((a) => !a.is_completed_by_agent);
        
        // Show completed + most recent pending, max 6 total
        const displayActions = [...completed, ...pending].slice(0, 6);

        state.recommendedActions = displayActions;
        console.log("📊 Updated recommended actions (accumulated, max 6):", {
          new: newActions,
          existing: existingActions.length,
          merged: displayActions.length,
          completed: completed.length,
          pending: pending.length,
        });
      }

      // Add emotions with smart limit (max 3)
      if (action.payload.emotions.length > 0) {
        const MAX_EMOTIONS = 3;
        const newEmotions = action.payload.emotions;

        // Define intensity priority for replacement (higher = remove first)
        const intensityPriority = {
          critical: 6,
          "very high": 5,
          high: 4,
          medium: 3,
          low: 2,
          "very low": 1,
        };
        const combinedEmotions = [...state.emotions, ...newEmotions];

        if (combinedEmotions.length > MAX_EMOTIONS) {
          const emotionsWithAge = combinedEmotions.map((emotion, index) => ({
            ...emotion,
            isNew: index >= state.emotions.length,
            priority:
              intensityPriority[
                emotion.intensity as keyof typeof intensityPriority
              ] || 2,
            index,
          }));

          emotionsWithAge.sort((a, b) => {
            if (a.isNew && !b.isNew) return -1;
            if (!a.isNew && b.isNew) return 1;
            if (!a.isNew && !b.isNew) return b.priority - a.priority;
            return a.index - b.index;
          });

          state.emotions = emotionsWithAge
            .slice(0, MAX_EMOTIONS)
            .map(
              ({
                isNew: _isNew,
                priority: _priority,
                index: _index,
                ...emotion
              }) => emotion
            );
          console.log(
            `📊 Limited emotions to ${MAX_EMOTIONS}, replaced ${
              combinedEmotions.length - MAX_EMOTIONS
            } high-intensity old ones`
          );
        } else {
          state.emotions = combinedEmotions;
          console.log("📊 Added emotions, total now:", state.emotions.length);
        }
      }

      // Note: Keywords are handled by keywordsSlice via separate dispatch in WebSocketProvider
    },
  },
});

export const {
  initializeConversation,
  resetConversation,
  addMessageToHistory,
  setAnalysisVisible,
  clearEmotions,
  receiveAnalysisFromWebSocket,
} = conversationSlice.actions;

export default conversationSlice.reducer;
