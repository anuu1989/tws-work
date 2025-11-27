import React from "react";
import appIconUrl from "../../assets/appIcon.png";

interface AppIconProps extends React.ImgHTMLAttributes<HTMLImageElement> {
  alt?: string;
}

export const AppIcon: React.FC<AppIconProps> = ({ alt = "app", ...props }) => {
  return <img src={appIconUrl} alt={alt} {...props} width={58} height={58} />;
};
