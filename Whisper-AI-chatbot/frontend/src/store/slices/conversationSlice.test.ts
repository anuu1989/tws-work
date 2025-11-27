import { describe, it, expect } from "vitest";
import conversationReducer, {
  receiveAnalysisFromWebSocket,
  resetConversation,
} from "./conversationSlice";

describe("conversationSlice - recommendedActions sticky completion", () => {
  it("should keep is_completed_by_agent=true once set (sticky behavior)", () => {
    // Initial state
    let state = conversationReducer(undefined, { type: "unknown" });

    // Turn 1: Action comes as false
    state = conversationReducer(
      state,
      receiveAnalysisFromWebSocket({
        keywords: [],
        emotions: [],
        recommendedActions: [
          { action: "Waive late payment fee", is_completed_by_agent: false },
        ],
        model: "groq",
      })
    );

    expect(state.recommendedActions).toEqual([
      { action: "Waive late payment fee", is_completed_by_agent: false },
    ]);

    // Turn 2: Action comes as true (agent said "I'll waive that fee")
    state = conversationReducer(
      state,
      receiveAnalysisFromWebSocket({
        keywords: [],
        emotions: [],
        recommendedActions: [
          { action: "Waive late payment fee", is_completed_by_agent: true },
        ],
        model: "groq",
      })
    );

    expect(state.recommendedActions).toEqual([
      { action: "Waive late payment fee", is_completed_by_agent: true },
    ]);

    // Turn 3: LLM returns false again (inconsistency)
    // State should KEEP it as true (sticky)
    state = conversationReducer(
      state,
      receiveAnalysisFromWebSocket({
        keywords: [],
        emotions: [],
        recommendedActions: [
          { action: "Waive late payment fee", is_completed_by_agent: false },
        ],
        model: "groq",
      })
    );

    expect(state.recommendedActions).toEqual([
      { action: "Waive late payment fee", is_completed_by_agent: true }, // Still true!
    ]);
  });

  it("should merge multiple actions correctly with sticky completion", () => {
    let state = conversationReducer(undefined, { type: "unknown" });

    // Turn 1: Two actions, both false
    state = conversationReducer(
      state,
      receiveAnalysisFromWebSocket({
        keywords: [],
        emotions: [],
        recommendedActions: [
          { action: "Waive late payment fee", is_completed_by_agent: false },
          {
            action: "Set up modified payment plan",
            is_completed_by_agent: false,
          },
        ],
        model: "groq",
      })
    );

    // Turn 2: First action becomes true
    state = conversationReducer(
      state,
      receiveAnalysisFromWebSocket({
        keywords: [],
        emotions: [],
        recommendedActions: [
          { action: "Waive late payment fee", is_completed_by_agent: true },
          {
            action: "Set up modified payment plan",
            is_completed_by_agent: false,
          },
        ],
        model: "groq",
      })
    );

    expect(state.recommendedActions[0].is_completed_by_agent).toBe(true);
    expect(state.recommendedActions[1].is_completed_by_agent).toBe(false);

    // Turn 3: Second action becomes true, first returns to false (LLM mistake)
    state = conversationReducer(
      state,
      receiveAnalysisFromWebSocket({
        keywords: [],
        emotions: [],
        recommendedActions: [
          { action: "Waive late payment fee", is_completed_by_agent: false }, // LLM says false
          {
            action: "Set up modified payment plan",
            is_completed_by_agent: true,
          },
        ],
        model: "groq",
      })
    );

    // Both should be true (sticky)
    expect(state.recommendedActions[0].is_completed_by_agent).toBe(true); // Stayed true!
    expect(state.recommendedActions[1].is_completed_by_agent).toBe(true);
  });

  it("should reset actions on new call", () => {
    let state = conversationReducer(undefined, { type: "unknown" });

    // Set some actions
    state = conversationReducer(
      state,
      receiveAnalysisFromWebSocket({
        keywords: [],
        emotions: [],
        recommendedActions: [
          { action: "Waive late payment fee", is_completed_by_agent: true },
        ],
        model: "groq",
      })
    );

    expect(state.recommendedActions.length).toBe(1);

    // Reset conversation (new call)
    state = conversationReducer(state, resetConversation());

    expect(state.recommendedActions).toEqual([]);
  });

  it("should accumulate actions across multiple turns (up to 6 max)", () => {
    let state = conversationReducer(undefined, { type: "unknown" });

    // Turn 1: LLM returns 2 actions
    state = conversationReducer(
      state,
      receiveAnalysisFromWebSocket({
        keywords: [],
        emotions: [],
        recommendedActions: [
          { action: "Waive late payment fee", is_completed_by_agent: false },
          { action: "Assess income and expenses", is_completed_by_agent: false },
        ],
        model: "groq",
      })
    );

    expect(state.recommendedActions.length).toBe(2);

    // Turn 2: LLM returns 2 different actions (accumulates to 4)
    state = conversationReducer(
      state,
      receiveAnalysisFromWebSocket({
        keywords: [],
        emotions: [],
        recommendedActions: [
          {
            action: "Set up modified payment plan",
            is_completed_by_agent: true,
          },
          { action: "Send financial counselling information", is_completed_by_agent: false },
        ],
        model: "groq",
      })
    );

    // Should accumulate: 2 from turn 1 + 2 from turn 2 = 4 total
    expect(state.recommendedActions.length).toBe(4);

    // Turn 3: LLM returns 3 more actions (accumulates to 7, but max is 6)
    state = conversationReducer(
      state,
      receiveAnalysisFromWebSocket({
        keywords: [],
        emotions: [],
        recommendedActions: [
          { action: "Defer payments for 3 months", is_completed_by_agent: false },
          { action: "Schedule follow-up call in 2 weeks", is_completed_by_agent: false },
          { action: "Send confirmation email", is_completed_by_agent: false },
        ],
        model: "groq",
      })
    );

    // Should be limited to 6 actions max
    expect(state.recommendedActions.length).toBe(6);
    
    // Completed actions should be shown first
    const completed = state.recommendedActions.filter(a => a.is_completed_by_agent);
    expect(state.recommendedActions.indexOf(completed[0])).toBeLessThan(
      state.recommendedActions.findIndex(a => !a.is_completed_by_agent)
    );
  });
});
