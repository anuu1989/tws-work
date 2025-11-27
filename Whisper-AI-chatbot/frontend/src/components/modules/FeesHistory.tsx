import React from "react";
import { Card, Button } from "@/components/BaseComponents";
import "@/styles/animations.css";

interface FeesHistoryProps {
  isVisible: boolean;
}

const FeesHistory: React.FC<FeesHistoryProps> = ({ isVisible }) => {
  if (!isVisible) return null;

  // Mock fee data
  const feesData = [
    { month: "'25 Avg.", amount: 75, color: "#D1D5DB" },
    { month: "Apr", amount: 74, color: "#6366F1" },
    { month: "May", amount: 98, color: "#D97706" },
    { month: "Jun", amount: 96, color: "#D97706" },
  ];

  const maxAmount = Math.max(...feesData.map((d) => d.amount));

  // Animation styles
  const animationStyle = {
    animation: "slideInFadeIn 0.5s ease-out forwards",
    animationDelay: "0.2s",
    opacity: 0,
  };

  return (
    <Card
        className="p-6 bg-white rounded-2xl shadow-lg border border-gray-100 flex-shrink-0"
        style={animationStyle}
      >
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-gray-800">Monthly Fees</h3>
          <Button variant="ghost" size="icon" className="text-gray-400 hover:text-gray-600">
            <svg
              width="20"
              height="20"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
            >
              <circle cx="12" cy="12" r="1" />
              <circle cx="19" cy="12" r="1" />
              <circle cx="5" cy="12" r="1" />
            </svg>
          </Button>
        </div>

        <p className="text-sm text-gray-600 mb-6">
          This customer&apos;s enquiry relates to their fee history.
        </p>

        <div className="relative mb-6">
          <div className="flex items-end justify-around h-64 gap-4 pb-8">
            {feesData.map((data, index) => {
              const heightPercentage = (data.amount / maxAmount) * 100;
              return (
                <div
                  key={index}
                  className="flex flex-col items-center flex-1 h-full justify-end"
                >
                  <span className="text-base font-semibold text-gray-700 mb-2">
                    ${data.amount}
                  </span>

                  <div
                    className="w-full rounded-t-lg transition-all duration-300"
                    style={{
                      height: `${heightPercentage}%`,
                      backgroundColor: data.color,
                      minHeight: "40px",
                    }}
                  />
                </div>
              );
            })}
          </div>

          <div className="flex justify-around">
            {feesData.map((data, index) => (
              <div key={index} className="flex-1 text-center">
                <span className="text-sm font-medium text-gray-600">
                  {data.month}
                </span>
              </div>
            ))}
          </div>
        </div>

        <div className="space-y-2 border-t pt-4">
          <div className="flex items-start">
            <span className="text-gray-700 mr-2">•</span>
            <p className="text-sm text-gray-700">
              Average of $75 per month prior to May/June.
            </p>
          </div>
          <div className="flex items-start">
            <span className="text-gray-700 mr-2">•</span>
            <p className="text-sm text-gray-700">
              April bill appears to be normal.
            </p>
          </div>
          <div className="flex items-start">
            <span className="text-gray-700 mr-2">•</span>
            <p className="text-sm text-gray-700">
              Large spike in May which continues in June.
            </p>
          </div>
        </div>
      </Card>
  );
};

export default FeesHistory;
