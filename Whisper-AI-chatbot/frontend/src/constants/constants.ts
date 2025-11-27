export const DOMAIN_SELECTION = {
  TITLE: "Welcome to the Groq POC AI Call Assistant",
  SUBTITLE: "Please select your domain to continue",
  BANKING: {
    TITLE: "Banking",
    DESCRIPTION:
      "Financial hardship, payment assistance, loan applications, and account management",
    FEATURES: [
      "Payment difficulty support",
      "Fraud detection & reporting",
      "Loan & payment plans",
    ],
    BUTTON: "Select Banking",
  },
  PUBLIC: {
    TITLE: "Public Sector",
    DESCRIPTION:
      "Government payments, childcare support, ATO assistance, and public services",
    FEATURES: [
      "Childcare payment assistance",
      "ATO debt management",
      "Government subsidy support",
    ],
    BUTTON: "Select Public Sector",
  },
} as const;

export const BRANDING = {
  BANK: {
    NAME: "BankingCo",
    SUBTITLE: "AI-Powered Customer Support",
  },
  PUBLIC: {
    NAME: "PublicTech",
    SUBTITLE: "AI-Powered Customer Support",
  },
} as const;

export const DASHBOARD = {
  STATS: {
    CALL_VOLUME: "Call volume",
    CALL_DURATION: "Call Duration",
    NEXT_CALL: "Next call",
    CUSTOMERS_WAITING: (count: number) => `${count} customers waiting in queue`,
    SINCE_LAST_WEEK: "Since last week",
  },
  TIME_PERIODS: {
    WEEK: "Week",
    MONTH: "Month",
    YEAR: "Year",
  },
  BUTTONS: {
    READY: "Ready",
    TAKE_BREAK: "Take a break",
  },
  TOPICS: {
    BANK: {
      BILLING_QUERY: "Billing Query",
      FINANCIAL_HARDSHIP: "Financial Hardship",
    },
    PUBLIC: {
      FEE_QUERY: "Fee Query",
      FINANCIAL_HARDSHIP: "Financial Hardship",
      TAX_INSTALLMENT: "Tax Installment",
    },
  },
  TABLE: {
    HEADERS: {
      ACCOUNT: "Account #",
      MYGOVID: "MyGovID",
      CUSTOMER: "Customer",
      DATE: "Date",
      TIME: "Time",
      CALL_DURATION: "Call Duration",
      TOPIC: "Topic",
      INTERACTION: "Interaction #",
      FOLLOW_UP: "Follow up?",
    },
    FOLLOW_UP: {
      YES: "Yes",
      NO: "No",
    },
  },
} as const;

export const CUSTOMER_INFO = {
  MEMBER_SINCE: (year: string) => `Member since ${year}`,
  ACCOUNT_LABEL: {
    BANK: "Acc#",
    PUBLIC: "MyGovID",
  },
  NOTES: [
    "Sam has called three times in the past 30 days",
    "A support case is open on Sam's account",
  ],
} as const;

export const CALL_STATUS = {
  STATUS: {
    RINGING: "Ringing",
    ACTIVE: "Active",
    ENDED: "Call Ended",
    IN_PROGRESS: "Call in progress",
  },
  BUTTONS: {
    ACCEPT: "Accept",
    DECLINE: "Decline",
    END_CALL: "End Call",
    END: "End",
  },
  INTERACTION_NUMBER: "Int# ",
} as const;

export const INCOMING_CALL = {
  TITLE: "Incoming Call",
  UNKNOWN_CALLER: "Unknown Caller",
  ACCOUNT_PREFIX: "Acc#",
  MEMBER_SINCE: (year: string) => `Member since ${year}`,
  BUTTONS: {
    ACCEPT: "Accept",
    DECLINE: "Decline",
  },
} as const;

export const TRANSCRIPT = {
  TITLE: "Live Transcript",
  INITIAL_MESSAGES: {
    CALL_TIME: (time: string) => `Sam called at ${time}.`,
    AUTH_SUCCESS: "Authentication completed successfully.",
    CONNECTED_INFO: (time: string, waitMinutes: number) =>
      `Connected at ${time}. On hold for ${waitMinutes} minutes.`,
  },
  SPEAKERS: {
    CUSTOMER: "Customer",
    AGENT: "Agent",
  },
  TRANSCRIBING: "Transcribing...",
} as const;

export const AI_SUGGESTIONS = {
  TITLE: "Ask the customer",
  DEFAULT_SUGGESTION:
    "We are missing some KYC information for this customer: Please can you provide us with your date of birth to ensure our records are complete?",
  METADATA: {
    LIFE_SUPPORT_LABEL: "Critical life-support systems:",
    LIFE_SUPPORT_VALUE: "None",
    LAST_UPDATED_LABEL: "Last updated:",
    LAST_UPDATED_VALUE: "2018",
  },
} as const;

export const SUGGESTED_ACTIONS = {
  TITLE: "Suggested Actions",
  EMPTY_STATE: "No actions suggested yet",
} as const;

export const SENTIMENT_ANALYSIS = {
  TITLE: "Sentiment Analysis",
  EMPTY_STATE: "No sentiment data available yet",
  TYPES: {
    URGENCY: "Urgency",
    ANXIETY: "Anxiety",
    COOPERATION: "Cooperation",
  },
  INTENSITY_LABELS: {
    VERY_LOW: "Very Low",
    LOW: "Low",
    MEDIUM: "Medium",
    HIGH: "High",
    VERY_HIGH: "Very High",
  },
} as const;

export const KEYWORDS = {
  TITLE: "AI Keyword Identification",
  EMPTY_STATE: "No keywords identified yet",
} as const;

export const FEES_HISTORY = {
  TITLE: "Fees & Billing History",
  SUBTITLE: "Last 6 months",
  ACCOUNT_NUMBER: "Account #8788 9013",
  MONTHS: ["May", "June", "July", "August", "September", "October"] as const,
} as const;

export const SETTINGS = {
  TITLE: "Settings",
  MODEL_SELECTION: "Model Selection",
  PROVIDER: {
    TITLE: "LLM Provider",
    LABEL: "Select Provider",
    OPTIONS: {
      ANTHROPIC: "Anthropic (Claude)",
      GROQ: "Groq (Llama)",
      OPENAI: "OpenAI (GPT)",
    },
    SHORT_NAMES: {
      ANTHROPIC: "Anthropic",
      GROQ: "Groq",
      OPENAI: "Open AI",
    },
  },
  BUTTONS: {
    SAVE: "Save Changes",
    CANCEL: "Cancel",
    RESET_INTERFACE: "Reset interface",
  },
} as const;

export const ERRORS = {
  GENERIC: "An error occurred. Please try again.",
  NETWORK: "Network error. Please check your connection.",
  WEBSOCKET_DISCONNECTED: "Connection lost. Reconnecting...",
} as const;

export const LOADING = {
  GENERIC: "Loading...",
  CONNECTING: "Connecting...",
  PROCESSING: "Processing...",
} as const;
