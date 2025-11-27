import React from "react";

interface HomeIconProps {
  className?: string;
}

const HomeIcon: React.FC<HomeIconProps> = ({ className = "" }) => {
  return (
    <svg
      width="32"
      height="32"
      viewBox="0 0 32 32"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
    >
      <rect width="32" height="32" rx="16" fill="#F3F3F3" />
      <path
        d="M14.3337 22.6667V17.6667H17.667V22.6667H21.8337V16H24.3337L16.0003 8.5L7.66699 16H10.167V22.6667H14.3337Z"
        fill="#44425B"
      />
    </svg>
  );
};

export default HomeIcon;
