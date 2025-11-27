// File: src/components/icons/Profile.tsx
import React from "react";
// This import gives you a URL path to the SVG file
import profileIconUrl from "../../assets/profileIcon.jpg";

interface ProfileProps extends React.ImgHTMLAttributes<HTMLImageElement> {
  alt?: string;
}

/**
 * Renders the profile icon using a standard <img> tag.
 */
export const ProfileIcon: React.FC<ProfileProps> = ({
  alt = "Profile",
  ...props
}) => {
  return (
    <img
      src={profileIconUrl}
      alt={alt}
      {...props} // Pass props like className, width, height
    />
  );
};
