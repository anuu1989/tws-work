import React, { useState, useEffect, useRef } from "react";
import { useWebSocket } from "@/contexts/WebSocketProvider";
import { Button } from "./BaseComponents";
import { CALL_STATUS } from "@/constants/constants";

interface CallStatusPanelProps {
  isVisible: boolean;
}

const CallStatusPanel: React.FC<CallStatusPanelProps> = ({ isVisible }) => {
  const { callState, handleEndCall } = useWebSocket();
  const [callDuration, setCallDuration] = useState(0);
  const callStartTime = useRef<number | null>(null);
  const intervalRef = useRef<number | null>(null);

  // Start/stop timer based on visibility
  useEffect(() => {
    if (isVisible) {
      console.log("CallStatusPanel: Mounting - starting timer");
      // Record start time
      callStartTime.current = Date.now();
      setCallDuration(0);

      // Start interval
      intervalRef.current = window.setInterval(() => {
        if (callStartTime.current) {
          const elapsed = Math.floor(
            (Date.now() - callStartTime.current) / 1000
          );
          setCallDuration(elapsed);
        }
      }, 1000);

      console.log("Timer started with interval ID:", intervalRef.current);
    }

    // Cleanup on unmount or when isVisible becomes false
    return () => {
      console.log("CallStatusPanel: Cleaning up timer");
      if (intervalRef.current !== null) {
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
      callStartTime.current = null;
      setCallDuration(0);
    };
  }, [isVisible]);

  if (!isVisible) return null;

  // Format seconds to HH:MM:SS
  const formatTime = () => {
    const hours = Math.floor(callDuration / 3600);
    const minutes = Math.floor((callDuration % 3600) / 60);
    const seconds = callDuration % 60;

    return `${hours.toString().padStart(2, "0")}:${minutes
      .toString()
      .padStart(2, "0")}:${seconds.toString().padStart(2, "0")}`;
  };

  return (
    <div className="overflow-clip rounded-[inherit] size-full">
      <div className="p-[16px] relative size-full">
        <div className="content-stretch flex flex-col gap-[8px] items-start not-italic relative shrink-0 text-nowrap w-full whitespace-pre">
          <div className="content-stretch flex font-['Inter:Bold',_sans-serif] font-bold items-start justify-between leading-[24px] relative shrink-0 text-[16px] w-full">
            <p className="text-lg font-semibold text-[#44425b]">
              {CALL_STATUS.STATUS.IN_PROGRESS}
            </p>
            <p className="relative shrink-0 text-[#837fa7]">{formatTime()}</p>
          </div>
          <p className="font-['Inter:Regular',_sans-serif] font-[360] leading-[14px] relative shrink-0 text-[#055fd3] text-[12px] text-right">
            <span className="text-sm text-[#6c6c6c]">
              {CALL_STATUS.INTERACTION_NUMBER}
            </span>
            <span className="[text-decoration-skip-ink:none] [text-underline-position:from-font] decoration-solid font-['Inter:Medium',_sans-serif] font-medium not-italic underline">
              6500 9816 2340
            </span>
          </p>
        </div>
        <div className="content-stretch flex items-center overflow-clip relative shrink-0 w-full justify-center mt-1.5 ">
          <Button
            onClick={handleEndCall}
            disabled={callState !== "active"}
            className="bg-[#a64848] text-white font-semibold rounded-sm hover:bg-[#963838] transition-colors shadow-md w-[94px]"
          >
            {CALL_STATUS.BUTTONS.END}
          </Button>
        </div>
      </div>
    </div>
  );
};

export default CallStatusPanel;
