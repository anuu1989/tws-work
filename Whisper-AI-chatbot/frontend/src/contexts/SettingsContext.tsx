import React, { createContext, useContext, useState, type ReactNode } from "react";

type TranscriptionModel = "groq" | "anthropic" | "openai";

interface SettingsContextType {
  selectedModel: TranscriptionModel;
  setSelectedModel: (_model: TranscriptionModel) => void;
}

const SettingsContext = createContext<SettingsContextType | undefined>(undefined);

export const SettingsProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [selectedModel, setSelectedModel] = useState<TranscriptionModel>("groq");

  return (
    <SettingsContext.Provider value={{ selectedModel, setSelectedModel }}>
      {children}
    </SettingsContext.Provider>
  );
};

export const useSettings = () => {
  const context = useContext(SettingsContext);
  if (context === undefined) {
    throw new Error("useSettings must be used within a SettingsProvider");
  }
  return context;
};

