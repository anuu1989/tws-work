export interface CallStat {
  sinceLastWeek: string;
  isPositive: boolean;
}

export interface CallStats {
  callVolume: CallStat;
  callDuration: CallStat;
  nextCall: {
    customersWaiting: number;
  };
}

export interface CallHistoryItem {
  accountNumber: string;
  customer: string;
  date: string;
  time: string;
  duration: string;
  topic: string;
  interactionNumber: string;
  followUp: "Yes" | "No";
}

export const mockCallStats: CallStats = {
  callVolume: {
    sinceLastWeek: "5.4% increase",
    isPositive: true,
  },
  callDuration: {
    sinceLastWeek: "8.3% decrease",
    isPositive: true,
  },
  nextCall: {
    customersWaiting: 7,
  },
};

/**
 * Base call history data (domain-agnostic)
 * Topics will be adjusted based on selected domain
 */
export const baseCallHistory: Omit<CallHistoryItem, "topic">[] = [
  {
    accountNumber: "8788 9013",
    customer: "Trevor Denison",
    date: "29/10/2025",
    time: "11:04",
    duration: "00:14:21",
    interactionNumber: "6500 1209 5464",
    followUp: "No",
  },
  {
    accountNumber: "8717 8712",
    customer: "Richard Mathews",
    date: "29/10/2025",
    time: "10:22",
    duration: "00:39:11",
    interactionNumber: "6500 1209 5483",
    followUp: "Yes",
  },
  {
    accountNumber: "8714 8486",
    customer: "Michael Smith",
    date: "29/10/2025",
    time: "09:30",
    duration: "00:15:30",
    interactionNumber: "65005678 9101",
    followUp: "Yes",
  },
  {
    accountNumber: "8715 8210",
    customer: "Sarah Johnson",
    date: "28/10/2025",
    time: "16:31",
    duration: "00:45:20",
    interactionNumber: "6500 6789 0123",
    followUp: "No",
  },
  {
    accountNumber: "8716 8009",
    customer: "David Lee",
    date: "28/10/2025",
    time: "15:12",
    duration: "01:10:10",
    interactionNumber: "6500 7890 1234",
    followUp: "Yes",
  },
  {
    accountNumber: "8717 7182",
    customer: "Emily Davis",
    date: "28/10/2025",
    time: "13:51",
    duration: "01:50:05",
    interactionNumber: "6500 8901 2345",
    followUp: "No",
  },
  {
    accountNumber: "8718 7693",
    customer: "James Wilson",
    date: "28/10/2025",
    time: "12:04",
    duration: "01:00:40",
    interactionNumber: "65009012 3456",
    followUp: "Yes",
  },
  {
    accountNumber: "8719 0918",
    customer: "Olivia Brown",
    date: "28/10/2025",
    time: "11:17",
    duration: "01:30:50",
    interactionNumber: "6500 0123 4567",
    followUp: "No",
  },
  {
    accountNumber: "8717 2256",
    customer: "Laura Wilson",
    date: "28/10/2025",
    time: "10:41",
    duration: "00:25:01",
    interactionNumber: "6500 5432 1098",
    followUp: "No",
  },
  {
    accountNumber: "8717 9601",
    customer: "Dennis Loretto",
    date: "28/10/2025",
    time: "10:03",
    duration: "00:32:17",
    interactionNumber: "6500 5432 1098",
    followUp: "No",
  },
  {
    accountNumber: "8717 6672",
    customer: "Sam James",
    date: "28/10/2025",
    time: "09:51",
    duration: "00:09:58",
    interactionNumber: "6500 5432 1098",
    followUp: "No",
  },
  {
    accountNumber: "8717 0192",
    customer: "Wayne Johnson",
    date: "27/10/2025",
    time: "16:31",
    duration: "00:45:12",
    interactionNumber: "6500 5432 1098",
    followUp: "No",
  },
  {
    accountNumber: "8717 0287",
    customer: "Gary Hammonds",
    date: "27/10/2025",
    time: "15:09",
    duration: "00:22:46",
    interactionNumber: "6500 5432 1098",
    followUp: "No",
  },
  {
    accountNumber: "8717 0271",
    customer: "Laura Wilson",
    date: "27/10/2025",
    time: "14:41",
    duration: "00:27:51",
    interactionNumber: "6500 5432 1098",
    followUp: "No",
  },
  {
    accountNumber: "8717 7615",
    customer: "Randy Simons",
    date: "27/10/2025",
    time: "14:12",
    duration: "00:19:35",
    interactionNumber: "6500 5432 1098",
    followUp: "No",
  },
  {
    accountNumber: "8717 1209",
    customer: "Troy Smith",
    date: "27/10/2025",
    time: "13:40",
    duration: "00:12:51",
    interactionNumber: "6500 5432 1098",
    followUp: "No",
  },
];

/**
 * Generate call history with domain-specific topics
 */
export const generateCallHistory = (
  domain: "bank" | "public"
): CallHistoryItem[] => {
  const topicPattern = [
    domain === "public" ? "Fee Query" : "Billing Query",
    "Financial Hardship",
    domain === "public" ? "Tax Installment" : "Financial Hardship",
    domain === "public" ? "Fee Query" : "Billing Query",
    "Financial Hardship",
    domain === "public" ? "Tax Installment" : "Financial Hardship",
    domain === "public" ? "Fee Query" : "Billing Query",
    domain === "public" ? "Tax Installment" : "Financial Hardship",
    domain === "public" ? "Fee Query" : "Billing Query",
    "Financial Hardship",
    domain === "public" ? "Fee Query" : "Billing Query",
    domain === "public" ? "Tax Installment" : "Financial Hardship",
    "Financial Hardship",
    domain === "public" ? "Fee Query" : "Billing Query",
    "Financial Hardship",
    domain === "public" ? "Tax Installment" : "Financial Hardship",
  ];

  return baseCallHistory.map((call, index) => ({
    ...call,
    topic: topicPattern[index % topicPattern.length],
  }));
};
