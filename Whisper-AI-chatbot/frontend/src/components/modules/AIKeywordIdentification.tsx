import React from "react";
import { Badge } from "@/components/BaseComponents";
import { useAppSelector } from "@/store/hooks";
import SparkleIcon from "../icons/SparkleIcon";
import "@/styles/animations.css";

interface AIKeywordIdentificationProps {
  chatText?: string;
  isVisible: boolean;
}

const AIKeywordIdentification: React.FC<AIKeywordIdentificationProps> = ({
  isVisible,
}) => {
  const keywords = useAppSelector((state) => state.keywords.keywords);

  if (!isVisible) {
    return null;
  }

  // Animation styles
  const animationStyle = {
    animation: "slideInFadeIn 0.5s ease-out forwards",
    animationDelay: "0.1s",
    opacity: 0,
  };

  return (
    <div
        className="bg-white rounded-2xl shadow-lg border border-gray-100 overflow-hidden hover:shadow-xl transition-all duration-300 flex-shrink-0 w-full"
        style={animationStyle}
      >
        <div className="p-6 space-y-4">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-md font-bold text-[#44425B]">
              Keyword Detection
            </h3>
            <div className="w-8 h-8 flex items-center justify-center">
              <SparkleIcon />
            </div>
          </div>

          <div className="space-y-3">
            <div className="flex flex-wrap gap-2">
              {keywords.map((keyword, index) => (
                <Badge
                  key={`${keyword.keyword}-${index}`}
                  className={
                    "border-0 shadow-sm hover:shadow-md transition-all duration-200 bg-[#F3F3F3] text-[#44425B]"
                  }
                >
                  <span className="text-xs font-medium">{keyword.keyword}</span>
                  <span className="ml-1 text-xs opacity-75">
                    ({Math.round(keyword.confidence * 100)}%)
                  </span>
                </Badge>
              ))}
            </div>
          </div>
        </div>
      </div>
  );
};

export default AIKeywordIdentification;
