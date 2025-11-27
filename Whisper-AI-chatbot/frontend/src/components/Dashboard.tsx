import React from "react";
import IncomingCallModal from "./IncomingCallModal";
import { Button } from "./BaseComponents";
import { useAppSelector } from "@/store/hooks";
import {
  mockCallStats,
  generateCallHistory,
} from "@/mockData/mockDashboardData";

const Dashboard: React.FC = () => {
  const selectedDomain = useAppSelector((state) => state.domain.selectedDomain);

  const domainConfig = {
    bank: {
      accountLabel: "Account #",
      topics: ["Billing Query", "Financial Hardship"],
    },
    public: {
      accountLabel: "MyGovID",
      topics: ["Fee Query", "Financial Hardship", "Tax Installment"],
    },
  };

  const config =
    selectedDomain === "public" ? domainConfig.public : domainConfig.bank;

  // Use mock data from separate file
  const callStats = mockCallStats;
  const callHistory = generateCallHistory(
    selectedDomain || "bank"
  );

  // Generate mock bar chart data
  const generateBarChart = (count: number) => {
    return Array.from({ length: count }, (_, i) => {
      const height = Math.floor(Math.random() * 60) + 40; // Random height between 40-100
      return (
        <div
          key={i}
          className="flex flex-col justify-end"
          style={{
            height: "100%",
            marginRight: i < count - 1 ? "4px" : "0",
          }}
        >
          <div
            className="bg-blue-500 rounded-t-xs"
            style={{
              height: `${height}%`,
              width: "8px",
            }}
          ></div>
        </div>
      );
    });
  };

  return (
    <div className="min-h-screen bg-gray-50 pt-4 pb-6">
      <div className="max-w-5xl mx-auto">
        {/* Stats Cards */}
        <div className="grid grid-cols-3 gap-6 mb-6 min-h-px min-w-px">
          {/* Call Volume */}
          <div className="bg-white rounded-2xl shadow-sm border border-gray-100 p-4 max-h-fit">
            <div className="flex items-center justify-between mb-2">
              <p className="text-bold font-semibold text-gray-700">
                Call volume
              </p>
              <select className="text-xs border border-gray-200 rounded-lg px-3 py-1 text-gray-600 focus:outline-none focus:ring-2 focus:ring-blue-500">
                <option>Week</option>
                <option>Month</option>
                <option>Year</option>
              </select>
            </div>
            <div className="mb-2.5">
              <span className="text-sm text-gray-600">Since last week </span>
              <span
                className={`text-sm font-semibold ${
                  callStats.callVolume.isPositive
                    ? "text-blue-600"
                    : "text-red-600"
                }`}
              >
                {callStats.callVolume.sinceLastWeek}
              </span>
            </div>
            <div className="h-29 flex items-end justify-start rounded-sm p-2">
              {generateBarChart(24)}
            </div>
          </div>

          {/* Call Duration */}
          <div className="bg-white rounded-2xl shadow-sm border border-gray-100 p-4 max-h-fit">
            <div className="flex items-center justify-between mb-2">
              <h3 className="text-base font-semibold text-gray-700">
                Call Duration
              </h3>
              <select className="text-xs border border-gray-200 rounded-lg px-3 py-1 text-gray-600 focus:outline-none focus:ring-2 focus:ring-blue-500">
                <option>Week</option>
                <option>Month</option>
                <option>Year</option>
              </select>
            </div>
            <div className="mb-2.5">
              <span className="text-sm text-gray-600">Since last week </span>
              <span
                className={`text-sm font-semibold ${
                  callStats.callDuration.isPositive
                    ? "text-blue-600"
                    : "text-red-600"
                }`}
              >
                {callStats.callDuration.sinceLastWeek}
              </span>
            </div>
            <div className="h-29 flex items-end justify-start rounded-xs p-2">
              {generateBarChart(24)}
            </div>
          </div>

          {/* Next Call */}
          <div className="bg-white rounded-2xl shadow-sm border border-gray-100 p-4 max-h-fit">
            <div className="grid grid-row-3 gap-3 mb-6">
              <span className="text-base font-semibold text-gray-700">
                Next call
              </span>
              <p className="text-sm text-gray-600">
                {callStats.nextCall.customersWaiting} customers waiting in queue
              </p>
              <div className="flex space-x-1">
                {Array.from({ length: 7 }).map((_, i) => (
                  <div
                    key={i}
                    className="w-5 h-5 rounded-full bg-gray-200"
                  ></div>
                ))}
              </div>
            </div>

            <div className="space-y-2">
              <Button className="w-full bg-green-500 hover:bg-green-600 text-white font-semibold py-2 rounded-sm transition-colors">
                Ready
              </Button>
              <Button className="w-full bg-gray-200 hover:bg-gray-300 text-gray-700 font-semibold py-2 rounded-sm transition-colors">
                Take a break
              </Button>
            </div>
          </div>
        </div>

        <IncomingCallModal />

        <div className="bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden">
          <div className="w-full">
            {/* Table Header */}
            <div className="bg-gray-50 border-b border-gray-200">
              <div className="flex items-center px-6 py-4">
                <div className="w-[12%] text-xs font-semibold text-gray-700 tracking-wider">
                  {config.accountLabel}
                </div>
                <div className="w-[14%] text-xs font-semibold text-gray-700 tracking-wider">
                  Customer
                </div>
                <div className="w-[11%] text-xs font-semibold text-gray-700 tracking-wider">
                  Date
                </div>
                <div className="w-[8%] text-xs font-semibold text-gray-700 tracking-wider">
                  Time
                </div>
                <div className="w-[11%] text-xs font-semibold text-gray-700 tracking-wider">
                  Call Duration
                </div>
                <div className="w-[16%] text-xs font-semibold text-gray-700 tracking-wider">
                  Topic
                </div>
                <div className="w-[16%] text-xs font-semibold text-gray-700 tracking-wider">
                  Interaction #
                </div>
                <div className="w-[12%] text-xs font-semibold text-gray-700 tracking-wider text-center">
                  Follow up?
                </div>
              </div>
            </div>

            {/* Table Body */}
            <div className="bg-white divide-y divide-gray-100">
              {callHistory.map((call, index) => (
                <div
                  key={index}
                  className="flex items-center px-6 py-4 hover:bg-gray-50 transition-colors"
                >
                  <div className="w-[12%]">
                    <a
                      href="#"
                      className="text-sm font-medium text-blue-600 hover:underline"
                    >
                      {call.accountNumber}
                    </a>
                  </div>
                  <div className="w-[14%] text-sm text-gray-900">
                    {call.customer}
                  </div>
                  <div className="w-[11%] text-sm text-gray-600">
                    {call.date}
                  </div>
                  <div className="w-[8%] text-sm text-gray-600">
                    {call.time}
                  </div>
                  <div className="w-[11%] text-sm text-gray-600">
                    {call.duration}
                  </div>
                  <div className="w-[16%] text-sm text-gray-600">
                    {call.topic}
                  </div>
                  <div className="w-[16%]">
                    <a
                      href="#"
                      className="text-sm font-medium text-blue-600 hover:underline"
                    >
                      {call.interactionNumber}
                    </a>
                  </div>
                  <div className="w-[12%] text-center">
                    <span
                      className={`text-sm font-medium ${
                        call.followUp === "Yes"
                          ? "text-blue-600"
                          : "text-gray-600"
                      }`}
                    >
                      {call.followUp}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
