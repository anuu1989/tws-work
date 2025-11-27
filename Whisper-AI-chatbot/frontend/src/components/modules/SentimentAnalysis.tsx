import React from "react";
import type { SentimentData } from "@/store/slices/conversationSlice";
import SparkleIcon from "../icons/SparkleIcon";
import "@/styles/animations.css";

interface SentimentAnalysisProps {
  sentiment: SentimentData | null;
  isVisible: boolean;
}

const SentimentAnalysis: React.FC<SentimentAnalysisProps> = ({
  sentiment,
  isVisible,
}) => {
  if (!isVisible) {
    return null;
  }

  // Animation styles
  const animationStyle = {
    animation: "slideInFadeIn 0.5s ease-out forwards",
  };

  const getIntensityConfig = (
    type: "urgency" | "anxiety" | "cooperation",
    value: number
  ): { color: string; label: string } => {
    if (type === "cooperation") {
      let label: string;
      if (value >= 85) label = "Excellent";
      else if (value >= 75) label = "Great";
      else if (value >= 60) label = "Good";
      else if (value >= 40) label = "Moderate";
      else if (value >= 25) label = "Low";
      else label = "Very Low";

      const color =
        value >= 60 ? "#277DBC" : value >= 40 ? "#D69240" : "#A64848";

      return { color, label };
    } else {
      let label: string;
      if (value >= 85) label = "Critical";
      else if (value >= 75) label = "Very High";
      else if (value >= 60) label = "High";
      else if (value >= 40) label = "Moderate";
      else if (value >= 25) label = "Low";
      else label = "Very Low";

      const color =
        value >= 60 ? "#A64848" : value >= 40 ? "#D69240" : "#277DBC";

      return { color, label };
    }
  };

  const renderSentimentBar = (
    type: "urgency" | "anxiety" | "cooperation",
    value: number
  ) => {
    const { color, label } = getIntensityConfig(type, value);
    const displayName = type.charAt(0).toUpperCase() + type.slice(1);

    return (
      <div key={type}>
        <div className="flex items-center justify-between mb-2">
          <span className="text-base font-medium text-gray-700">
            {displayName}
          </span>
          <span className="text-base font-semibold text-gray-900 transition-all duration-1000">
            {`${label} (${value}%)`}
          </span>
        </div>
        <div className="w-full h-4 bg-gray-200 rounded-full overflow-hidden relative">
          <div
            className="h-full rounded-full absolute top-0 left-0"
            style={{
              width: `${value}%`,
              backgroundColor: color,
              transition: "width 1s ease-out, background-color 1s ease-out",
            }}
          />
        </div>
      </div>
    );
  };

  return (
    <div
        className="bg-white rounded-2xl shadow-lg border border-gray-100 overflow-hidden hover:shadow-xl transition-all duration-300 flex-shrink-0 w-full"
        style={animationStyle}
      >
        <div className="p-6 space-y-4">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-md font-bold text-[#44425B]">
              Sentiment analysis
            </h3>
            <div className="w-8 h-8 flex items-center justify-center">
              <SparkleIcon />
            </div>
          </div>

          {sentiment && (
            <div className="space-y-5">
              {renderSentimentBar("anxiety", sentiment.anxiety)}

              {renderSentimentBar("urgency", sentiment.urgency)}

              {renderSentimentBar("cooperation", sentiment.cooperation)}
            </div>
          )}
        </div>
      </div>
  );
};

export default SentimentAnalysis;
