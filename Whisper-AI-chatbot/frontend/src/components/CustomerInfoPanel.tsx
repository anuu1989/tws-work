import React from "react";
import PigIcon from "./icons/PigIcon";
import CardIcon from "./icons/CardIcon";
import CarIcon from "./icons/CarIcon";
import HomeIcon from "./icons/HomeIcon";
import { useAppSelector } from "@/store/hooks";

interface CustomerInfoPanelProps {
  isVisible: boolean;
}

const CustomerInfoPanel: React.FC<CustomerInfoPanelProps> = ({ isVisible }) => {
  const selectedDomain = useAppSelector((state) => state.domain.selectedDomain);
  const accountLabel = selectedDomain === "public" ? "MyGovID" : "Acc#";

  if (!isVisible) return null;

  return (
    <>
      {/* Customer Header */}
      <div className="content-stretch flex items-start justify-between relative shrink-0 w-full">
        <p className="font-['Inter:Bold',_sans-serif] font-bold leading-[32px] not-italic relative shrink-0 text-[#44425b] text-[24px] text-nowrap whitespace-pre">
          Sam Smith
        </p>
        <div className="content-stretch flex gap-[8px] items-center relative shrink-0">
          <div className="bg-[#f3f3f3] content-stretch flex flex-col gap-[8px] items-center justify-center overflow-clip relative rounded-[100px] shrink-0 size-[32px]">
            <PigIcon />
          </div>
          <div className="bg-[#f3f3f3] content-stretch flex flex-col gap-[8px] items-center justify-center overflow-clip relative rounded-[100px] shrink-0 size-[32px]">
            <CardIcon />
          </div>
          <div className="bg-[#f3f3f3] content-stretch flex flex-col gap-[8px] items-center justify-center overflow-clip relative rounded-[100px] shrink-0 size-[32px]">
            <CarIcon />
          </div>
          <div className="bg-[#f3f3f3] content-stretch flex flex-col gap-[8px] items-center justify-center overflow-clip relative rounded-[100px] shrink-0 size-[32px]">
            <HomeIcon />
          </div>
        </div>
      </div>
      <div className="content-stretch flex gap-[12px] items-center relative shrink-0">
        <p className="font-['Inter:Regular',_sans-serif] font-[360] leading-[14px] not-italic relative shrink-0 text-[#055fd3] text-[12px] text-nowrap text-right whitespace-pre">
          <span className="text-sm text-[#6c6c6c] text-gray-600">
            {accountLabel}{" "}
          </span>
          <span className="[text-decoration-skip-ink:none] [text-underline-position:from-font] decoration-solid font-['Inter:Medium',_sans-serif] font-medium underline">
            8789 3046
          </span>
        </p>
        <div className="bg-[darkgrey] rounded-[100px] shrink-0 size-[4px]"></div>
        <p className="font-['Inter:Italic',_sans-serif] font-[360] italic leading-[14px] relative shrink-0 text-[#6c6c6c] text-[12px] text-nowrap whitespace-pre">
          Member since 2013
        </p>
      </div>

      {/* Quick Action Icons */}

      {/* Customer Info List */}

      <ul className="font-['Inter:Regular',_sans-serif] font-[360] leading-[1] not-italic relative shrink-0 text-[#6c6c6c] text-[12px] text-nowrap list-disc pl-5">
        <li className="mb-0">Sam has called three times in the past 30 days</li>
        <li className="leading-[14px]">
          A support case is open on Sam&apos;s account
        </li>
      </ul>
    </>
  );
};

export default CustomerInfoPanel;
