import React from "react";
import { render, screen } from "@testing-library/react";
import { describe, test, expect, beforeEach, vi } from "vitest";
import { Provider } from "react-redux";
import { configureStore } from "@reduxjs/toolkit";
import keywordsReducer from "./store/slices/keywordsSlice";
import conversationReducer from "./store/slices/conversationSlice";
import feeReducer from "./store/slices/feeSlice";
import domainReducer, { type Domain } from "./store/slices/domainSlice";
import App from "./App.tsx";
import "@testing-library/jest-dom";

// Create a test store with domain pre-selected
const createTestStore = () => {
  return configureStore({
    reducer: {
      keywords: keywordsReducer,
      conversation: conversationReducer,
      fee: feeReducer,
      domain: domainReducer,
    },
    preloadedState: {
      domain: {
        selectedDomain: "bank" as Domain, // Pre-select bank domain for tests
      },
    },
  });
};

const TestWrapper = ({ children }: { children: React.ReactNode }) => {
  const testStore = createTestStore();
  return <Provider store={testStore}>{children}</Provider>;
};

describe("App Component", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  test("renders BankingCo title", () => {
    render(<App />, { wrapper: TestWrapper });
    const titleElement = screen.getByText(/BankingCo/i);
    expect(titleElement).toBeInTheDocument();
  });

  test("displays AI-Powered Customer Support subtitle", () => {
    render(<App />, { wrapper: TestWrapper });
    const subtitleElement = screen.getByText(/AI-Powered Customer Support/i);
    expect(subtitleElement).toBeInTheDocument();
  });

  test("shows Dashboard when no call is active", () => {
    render(<App />, { wrapper: TestWrapper });
    // Dashboard should show "Next call" section
    const nextCallText = screen.getByText(/Next call/i);
    expect(nextCallText).toBeInTheDocument();
  });

  test("displays Dashboard call volume section", () => {
    render(<App />, { wrapper: TestWrapper });
    const callVolumeText = screen.getByText(/Call volume/i);
    expect(callVolumeText).toBeInTheDocument();
  });

  test("displays Dashboard call duration section", () => {
    render(<App />, { wrapper: TestWrapper });
    const callDurationTexts = screen.getAllByText(/Call duration/i);
    expect(callDurationTexts.length).toBeGreaterThan(0);
  });

  test("displays Ready button in Dashboard", () => {
    render(<App />, { wrapper: TestWrapper });
    const readyButton = screen.getByText(/Ready/i);
    expect(readyButton).toBeInTheDocument();
  });
});
