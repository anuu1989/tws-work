import React from "react";

interface CheckmarkIconProps {
  className?: string;
}

const CheckmarkIcon: React.FC<CheckmarkIconProps> = ({ className = "" }) => {
  return (
    <svg
      className={className}
      fill="none"
      stroke="currentColor"
      viewBox="0 0 24 24"
      xmlns="http://www.w3.org/2000/svg"
      strokeWidth={3}
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M5 13l4 4L19 7" />
    </svg>
  );
};

export default CheckmarkIcon;

