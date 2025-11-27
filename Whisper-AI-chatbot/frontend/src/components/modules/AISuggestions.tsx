import React, { useState, useEffect, useRef, useCallback } from "react";
import { useWebSocket } from "@/contexts/WebSocketProvider";
import SparkleIcon from "@/components/icons/SparkleIcon";
import CheckmarkIcon from "@/components/icons/CheckmarkIcon";
import { AI_SUGGESTIONS } from "@/constants/constants";
import "@/styles/animations.css";

interface AISuggestionsProps {
  isVisible: boolean;
  suggestion?: string;
}

const TIMING = {
  CALL_STABLE_DELAY: 1000, // Delay before showing suggestion after call active
  COMPLETION_DELAY: 500, // Delay before marking as completed
  COMPLETED_DISPLAY: 2000, // How long to show completed state
  FADE_OUT_DURATION: 500, // Fade out animation duration
  QUICK_HIDE_DELAY: 1500, // Quick hide on new activity after completion
} as const;

const TOTAL_HIDE_DELAY =
  TIMING.COMPLETION_DELAY + TIMING.COMPLETED_DISPLAY + TIMING.FADE_OUT_DURATION;

type SuggestionStatus =
  | "hidden" // Not visible at all
  | "idle" // Visible but waiting for call to be active
  | "showing" // Showing suggestion, waiting for agent response
  | "agent-responded" // Agent has said the suggestion, waiting for customer response
  | "completed" // Checkmark is displayed (waiting for fade out)
  | "fading-out"; // Animation is running

const checkTextMatch = (
  text: string,
  suggestion: string,
  threshold = 0.5
): boolean => {
  const normalize = (str: string) =>
    str
      .toLowerCase()
      .replace(/[^\w\s]/g, "")
      .trim();

  const normalizedText = normalize(text);
  const normalizedSuggestion = normalize(suggestion);

  const suggestionWords = normalizedSuggestion.split(/\s+/);
  const matchingWords = suggestionWords.filter((word) =>
    normalizedText.includes(word)
  );

  return matchingWords.length / suggestionWords.length >= threshold;
};

const AISuggestions: React.FC<AISuggestionsProps> = ({
  isVisible,
  suggestion = AI_SUGGESTIONS.DEFAULT_SUGGESTION,
}) => {
  const [status, setStatus] = useState<SuggestionStatus>("hidden");
  const [agentAskedQuestion, setAgentAskedQuestion] = useState(false);
  const [customerResponded, setCustomerResponded] = useState(false);

  const { speakerActivities, callState } = useWebSocket();

  const timersRef = useRef<ReturnType<typeof setTimeout>[]>([]);

  const clearAllTimers = useCallback(() => {
    timersRef.current.forEach(clearTimeout);
    timersRef.current = [];
  }, []);

  useEffect(() => {
    clearAllTimers();

    if (isVisible) {
      setStatus("idle");
    } else {
      setStatus("hidden");
      setAgentAskedQuestion(false);
      setCustomerResponded(false);
    }

    return () => clearAllTimers();
  }, [isVisible, clearAllTimers]);

  useEffect(() => {
    if (status === "hidden") return;

    if (status === "idle" && callState === "active") {
      const timer = setTimeout(() => {
        setStatus("showing");
      }, TIMING.CALL_STABLE_DELAY);
      timersRef.current.push(timer);
    }

    if (
      status === "showing" &&
      !agentAskedQuestion &&
      speakerActivities &&
      speakerActivities.length > 0
    ) {
      const recentAgentMessages = speakerActivities
        .filter(
          (activity) =>
            activity.speaker === "agent" && activity.text && !activity.isLoading
        )
        .slice(-3);

      const hasMatch = recentAgentMessages.some((activity) =>
        checkTextMatch(activity.text!, suggestion)
      );

      if (hasMatch) {
        setAgentAskedQuestion(true);
        setStatus("agent-responded");
      }
    }

    if (
      status === "agent-responded" &&
      !customerResponded &&
      speakerActivities &&
      speakerActivities.length > 0
    ) {
      const lastActivity = speakerActivities[speakerActivities.length - 1];

      if (
        lastActivity?.speaker === "customer" &&
        lastActivity?.text &&
        !lastActivity?.isLoading
      ) {
        setCustomerResponded(true);

        clearAllTimers();

        const completedTimer = setTimeout(() => {
          setStatus("completed");
        }, TIMING.COMPLETION_DELAY);

        const fadeOutTimer = setTimeout(() => {
          setStatus("fading-out");
        }, TIMING.COMPLETION_DELAY + TIMING.COMPLETED_DISPLAY);

        const hideTimer = setTimeout(() => {
          setStatus("hidden");
        }, TOTAL_HIDE_DELAY);

        timersRef.current.push(completedTimer, fadeOutTimer, hideTimer);
      }
    }

    if (status === "completed" || status === "fading-out") {
      const lastActivity = speakerActivities[speakerActivities.length - 1];

      if (lastActivity?.text && !lastActivity?.isLoading) {
        clearAllTimers();

        const quickHideTimer = setTimeout(() => {
          setStatus("hidden");
        }, TIMING.QUICK_HIDE_DELAY);

        timersRef.current.push(quickHideTimer);
      }
    }

    return () => {
      // Explicit `clearAllTimers()` is used inside the `customerResponded` transition.
    };
  }, [
    status,
    callState,
    speakerActivities,
    suggestion,
    agentAskedQuestion,
    customerResponded,
    clearAllTimers,
  ]);

  const isSuggestionVisible =
    status === "showing" || status === "agent-responded";
  const isCompleted = status === "completed" || status === "fading-out";
  const isAnimatingOut = status === "fading-out";

  if (!isVisible || status === "hidden") {
    return null;
  }

  const getAnimationStyle = () => {
    if (isAnimatingOut) {
      return {
        animation: "fadeOutSlideUp 0.5s ease-in forwards",
        opacity: 1,
      };
    }
    return {
      animation: "slideInFadeIn 0.5s ease-out forwards",
      animationDelay: "0.1s",
      opacity: 0,
    };
  };

  return (
    <div
      className={`rounded-2xl shadow-lg border overflow-hidden hover:shadow-xl flex-shrink-0 transition-all duration-500 w-full ${
        isCompleted
          ? "bg-gradient-to-br from-green-50 to-green-100 border-green-200"
          : "bg-white border-gray-100"
      }`}
      style={getAnimationStyle()}
    >
      <div className="p-6 w-full">
        {!isCompleted ? (
          <>
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-md font-bold text-[#44425B]">
                {AI_SUGGESTIONS.TITLE}
              </h3>
              <div className="w-8 h-8 flex items-center justify-center">
                <SparkleIcon />
              </div>
            </div>

            {isSuggestionVisible && (
              <div style={getAnimationStyle()}>
                <div className="bg-gradient-to-r from-blue-50 to-indigo-50 rounded-lg p-4 border border-blue-100">
                  <p className="text-base text-gray-700 italic leading-relaxed">
                    {suggestion}
                  </p>
                </div>
                <div className="mt-4 flex items-start space-x-2 text-sm text-gray-500">
                  <span className="font-medium">
                    {AI_SUGGESTIONS.METADATA.LIFE_SUPPORT_LABEL}
                  </span>
                  <span className="font-semibold text-gray-700">
                    {AI_SUGGESTIONS.METADATA.LIFE_SUPPORT_VALUE}
                  </span>
                </div>
                <div className="mt-1 text-sm text-gray-500">
                  <span className="font-medium">
                    {AI_SUGGESTIONS.METADATA.LAST_UPDATED_LABEL}
                  </span>
                  <span className="ml-1 font-semibold text-gray-700">
                    {AI_SUGGESTIONS.METADATA.LAST_UPDATED_VALUE}
                  </span>
                </div>
              </div>
            )}
          </>
        ) : (
          <>
            <div
              className="flex flex-col items-center justify-center py-8"
              style={{
                animation: "scaleIn 0.5s ease-out forwards",
                opacity: 0,
              }}
            >
              <div className="w-10 h-10 bg-gradient-to-br from-green-400 to-green-500 rounded-full flex items-center justify-center mb-4 shadow-lg">
                <CheckmarkIcon className="w-12 h-12 text-white checkmark-icon" />
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
};

export default AISuggestions;
