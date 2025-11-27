import React, { useEffect, useRef } from "react";
import { useWebSocket } from "../contexts/WebSocketProvider";
import TypingText from "./TypingText";
import { TRANSCRIPT } from "@/constants/constants";

// --- Main Agent Interface Component ---

const LiveTranscriptInterface: React.FC = () => {
  // Get WebSocket context
  const { speakerActivities } = useWebSocket();

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const previousLengthRef = useRef(0);

  useEffect(() => {
    // Only scroll if new messages were added (length increased)
    if (
      speakerActivities &&
      speakerActivities.length > previousLengthRef.current
    ) {
      messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
    }

    // Update the previous length
    previousLengthRef.current = speakerActivities?.length || 0;
  }, [speakerActivities]);

  const renderContent = () => {
    // Always show the speaker activity interface
    return (
      <div className="flex flex-col overflow-auto rounded-[inherit] size-full">
        <div className="content-stretch items-center flex flex-col font-['Inter:Regular',_sans-serif] font-[360] gap-[8px] pb-[32px] pt-[16px] px-[16px] items-center leading-[14px] not-italic relative shrink-0 text-[#6c6c6c] text-[12px] text-nowrap whitespace-pre">
          <TypingText
            text={TRANSCRIPT.INITIAL_MESSAGES.CALL_TIME("13:08")}
            delay={0}
            speed={30}
          />
          <TypingText
            text={TRANSCRIPT.INITIAL_MESSAGES.AUTH_SUCCESS}
            delay={700}
            speed={30}
          />
          <TypingText
            text={TRANSCRIPT.INITIAL_MESSAGES.CONNECTED_INFO("13:35", 17)}
            delay={1800}
            speed={30}
          />
        </div>

        {speakerActivities &&
          speakerActivities.map((activity) => (
            <div
              key={activity.id}
              className={`flex pr-[16px] pl-[16px] mb-[21px] ${
                activity.speaker === "customer"
                  ? "items-start relative"
                  : "justify-end relative"
              }`}
            >
              <div
                className={`max-w-xs lg:max-w-md px-4 py-3 rounded-lg shadow-sm ${
                  activity.speaker === "customer"
                    ? "bg-gray-100 text-gray-800"
                    : "bg-[#44425B] text-white"
                }`}
              >
                {activity.isLoading ? (
                  <div className="mt-1 flex items-center space-x-1">
                    <div
                      className="w-2 h-2 rounded-full animate-bounce bg-current opacity-75"
                      style={{ animationDelay: "0ms" }}
                    ></div>
                    <div
                      className="w-2 h-2 rounded-full animate-bounce bg-current opacity-75"
                      style={{ animationDelay: "150ms" }}
                    ></div>
                    <div
                      className="w-2 h-2 rounded-full animate-bounce bg-current opacity-75"
                      style={{ animationDelay: "300ms" }}
                    ></div>
                  </div>
                ) : activity.text ? (
                  <p className="mt-1 text-sm whitespace-pre-wrap">
                    {activity.text}
                  </p>
                ) : (
                  <p className="mt-1 text-sm italic opacity-75">
                    {TRANSCRIPT.TRANSCRIBING}
                  </p>
                )}
              </div>
            </div>
          ))}
        <div ref={messagesEndRef} />
      </div>
    );
  };

  return (
    <div className="basis-0 bg-[#eaeef2] grow min-h-px min-w-px relative rounded-[16px] shrink-0 w-full">
      {renderContent()}
    </div>
  );
};

export default LiveTranscriptInterface;
