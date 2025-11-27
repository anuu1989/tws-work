import React, { useState, useRef, useEffect } from "react";
import LiveTranscriptInterface from "@/components/LiveTranscriptInterface";
import AIKeywordIdentification from "@/components/modules/AIKeywordIdentification";
import SentimentAnalysis from "@/components/modules/SentimentAnalysis";
import FeesHistory from "@/components/modules/FeesHistory";
import AISuggestions from "@/components/modules/AISuggestions";
import SuggestedActions from "@/components/modules/SuggestedActions";
import CustomerInfoPanel from "./CustomerInfoPanel";
import CallStatusPanel from "./CallStatusPanel";
import Dashboard from "./Dashboard";
import { AppIcon } from "./icons/AppIcon";
import NotificationIcon from "./icons/Notification";
import SeetingsIcon from "./icons/Settings";
import { ProfileIcon } from "./icons/Profile";
import SettingsModal from "./SettingsModal";
import { useAppSelector } from "@/store/hooks";
import { useWebSocket } from "@/contexts/WebSocketProvider";
import { BRANDING } from "@/constants/constants";

const MainLayout: React.FC = () => {
  const [isSettingsOpen, setIsSettingsOpen] = useState<boolean>(false);

  const rightColumnRef = useRef<HTMLDivElement>(null);
  const feesHistoryRef = useRef<HTMLDivElement>(null);

  const prevIsFeesVisibleRef = useRef<boolean>(false);

  const isAnalysisVisible = useAppSelector(
    (state) => state.conversation.isAnalysisVisible
  );
  const sentimentData = useAppSelector(
    (state) => state.conversation.sentimentData
  );
  const recommendedActions = useAppSelector(
    (state) => state.conversation.recommendedActions
  );
  const selectedDomain = useAppSelector((state) => state.domain.selectedDomain);

  const brandConfig =
    selectedDomain === "public" ? BRANDING.PUBLIC : BRANDING.BANK;

  const isFeesVisible = useAppSelector((state) => state.fee.isVisible);

  // Get call state from WebSocket
  const { callState } = useWebSocket();
  const isCallActive = callState === "active";

  const scrollToElement = (element: HTMLDivElement | null) => {
    if (!element || !rightColumnRef.current) return;

    const container = rightColumnRef.current;
    const elementTop = element.offsetTop;
    const containerScrollTop = container.scrollTop;
    const offset = 20;

    const targetScroll = elementTop - offset;

    if (
      targetScroll < containerScrollTop ||
      targetScroll > containerScrollTop + container.clientHeight
    ) {
      container.scrollTo({
        top: targetScroll,
        behavior: "smooth",
      });
    }
  };

  // Scroll to fee history when it becomes visible
  useEffect(() => {
    if (isFeesVisible && !prevIsFeesVisibleRef.current) {
      setTimeout(() => {
        scrollToElement(feesHistoryRef.current);
      }, 100);
    }
    prevIsFeesVisibleRef.current = isFeesVisible;
  }, [isFeesVisible]);
  const showCallInterface = callState === "ringing" || callState === "active";

  return (
    <div className="bg-[#fbfafc] box-border content-stretch flex flex-col gap-[16px] items-center pb-[32px] pt-0 px-0 relative w-full min-h-screen">
      <div className="h-[72px] relative shrink-0 w-full">
        <div className="flex flex-row items-center overflow-clip rounded-[inherit] size-full">
          <div className="box-border content-stretch flex h-[72px] items-center justify-between p-[32px] relative w-full">
            <div className="flex items-center">
              <AppIcon />
              <div>
                <p className="font-['Inter:Semi_Bold',_sans-serif] font-semibold leading-[22px] relative shrink-0 text-[#44425B] text-[18px]">
                  {brandConfig.NAME}
                </p>
                <p className="font-['Inter:Medium',_sans-serif] font-medium leading-[16px] text-[#6C6C6C] text-[12px]">
                  {brandConfig.SUBTITLE}
                </p>
              </div>
            </div>

            <div className="flex items-center space-x-3 pr-3">
              <NotificationIcon className="w-6 h-6" />

              <button
                onClick={() => setIsSettingsOpen(true)}
                className="text-gray-600 hover:text-gray-800 transition-colors p-2 hover:bg-gray-100 rounded-lg"
                aria-label="Settings"
              >
                <SeetingsIcon className="w-6 h-6" />
              </button>

              <ProfileIcon className="w-10 h-10 rounded-full border-2 border-gray-300" />
            </div>
          </div>
        </div>
      </div>

      {/* Settings Modal */}
      <SettingsModal
        isOpen={isSettingsOpen}
        onClose={() => setIsSettingsOpen(false)}
      />
      {!showCallInterface ? (
        <Dashboard />
      ) : callState === "active" ? (
        <div className="basis-0 content-stretch flex flex-col gap-[24px] grow items-start min-h-px min-w-px relative shrink-0 w-[960px]">
          <div className="content-stretch flex gap-[24px] items-center relative shrink-0 w-full">
            <div className="bg-white box-border content-stretch flex flex-col gap-[8px] items-start overflow-clip p-[16px] relative rounded-[16px] shrink-0 w-[600px]">
              <CustomerInfoPanel isVisible={true} />
            </div>
            <div className="basis-0 bg-white grow h-full min-h-px min-w-px relative rounded-[16px] shrink-0">
              <CallStatusPanel isVisible={true} />
            </div>
          </div>

          <div className="basis-0 content-stretch flex gap-[24px] grow items-start min-h-px min-w-px relative shrink-0 w-full">
            <div className="content-stretch flex flex-col gap-[16px] h-full items-start overflow-clip relative shrink-0 w-[600px] z-[2]">
              <LiveTranscriptInterface />
            </div>
            <div
              ref={rightColumnRef}
              className="basis-0 content-stretch flex flex-col gap-4 grow h-full items-start min-h-px min-w-px overflow-y-auto relative rounded-[16px] shrink-0 z-[1]"
            >
              <AISuggestions isVisible={isCallActive} />
              {isFeesVisible && (
                <div ref={feesHistoryRef} className="w-full">
                  <FeesHistory isVisible={isFeesVisible} />
                </div>
              )}
              <SuggestedActions
                isVisible={isAnalysisVisible}
                recommendedActions={recommendedActions}
              />

              <SentimentAnalysis
                sentiment={sentimentData}
                isVisible={isAnalysisVisible}
              />
              <AIKeywordIdentification isVisible={isAnalysisVisible} />
            </div>
          </div>
        </div>
      ) : (
        <Dashboard />
      )}
    </div>
  );
};

export default MainLayout;
