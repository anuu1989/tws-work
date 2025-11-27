import React from "react";
import SparkleIcon from "@/components/icons/SparkleIcon";
import { Check } from "lucide-react";
import "@/styles/animations.css";

export interface RecommendedAction {
  action: string;
  is_completed_by_agent: boolean;
}

interface SuggestedActionsProps {
  isVisible: boolean;
  recommendedActions?: RecommendedAction[];
}

const SuggestedActions: React.FC<SuggestedActionsProps> = ({
  isVisible,
  recommendedActions = [],
}) => {

  if (!isVisible) {
    return null;
  }

  const animationStyle = {
    animation: "slideInFadeIn 0.5s ease-out forwards",
    animationDelay: "0.15s",
    opacity: 0,
  };

  return (
    <div
        className="rounded-2xl shadow-lg border border-gray-100 overflow-hidden hover:shadow-xl flex-shrink-0 transition-all duration-500 w-full bg-white"
        style={animationStyle}
      >
        <div className="p-6 w-full">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-md font-bold text-[#44425B]">
              Suggested actions
            </h3>
            <div className="w-8 h-8 flex items-center justify-center">
              <SparkleIcon />
            </div>
          </div>

          {/* Actions List */}
          <div className="space-y-3">
            {recommendedActions.length > 0 &&
              recommendedActions.map((actionItem, index) => (
                <div
                  key={`${actionItem.action}-${index}`}
                  className="flex items-start gap-3 transition-all duration-300"
                >
                  {/* Checkbox */}
                  <div
                    className={`w-6 h-6 rounded flex items-center justify-center flex-shrink-0 mt-0.5 transition-all duration-300 ${
                      actionItem.is_completed_by_agent
                        ? "bg-gray-200 border-gray-300"
                        : "bg-white border-2 border-gray-300"
                    }`}
                  >
                    {actionItem.is_completed_by_agent && (
                      <Check className="w-4 h-4 text-gray-600" />
                    )}
                  </div>

                  {/* Action Text */}
                  <p
                    className={`text-base leading-relaxed transition-all duration-300 ${
                      actionItem.is_completed_by_agent
                        ? "text-gray-400 line-through"
                        : "text-gray-700"
                    }`}
                  >
                    {actionItem.action}
                  </p>
                </div>
              ))}
          </div>
        </div>
      </div>
  );
};

export default SuggestedActions;
