import React from "react";

interface NotificationIconProps {
  className?: string;
}

const NotificationIcon: React.FC<NotificationIconProps> = ({ className = "" }) => {
  return (
    <svg
      width="20"
      height="24"
      viewBox="0 0 20 24"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
    >
      <path
        d="M0 20.4V18H2.4V9.6C2.4 7.94 2.9 6.4652 3.9 5.1756C4.9 3.886 6.2 3.0408 7.8 2.64V1.8C7.8 1.3 7.9752 0.875203 8.3256 0.525603C8.676 0.176003 9.1008 0.000802727 9.6 2.72727e-06C10.0992 -0.000797273 10.5244 0.174403 10.8756 0.525603C11.2268 0.876803 11.4016 1.3016 11.4 1.8V2.64C13 3.04 14.3 3.8852 15.3 5.1756C16.3 6.466 16.8 7.9408 16.8 9.6V18H19.2V20.4H0ZM9.6 24C8.94 24 8.3752 23.7652 7.9056 23.2956C7.436 22.826 7.2008 22.2608 7.2 21.6H12C12 22.26 11.7652 22.8252 11.2956 23.2956C10.826 23.766 10.2608 24.0008 9.6 24ZM4.8 18H14.4V9.6C14.4 8.28 13.93 7.15 12.99 6.21C12.05 5.27 10.92 4.8 9.6 4.8C8.28 4.8 7.15 5.27 6.21 6.21C5.27 7.15 4.8 8.28 4.8 9.6V18Z"
        fill="#44425B"
      />
    </svg>
  );
};

export default NotificationIcon;
