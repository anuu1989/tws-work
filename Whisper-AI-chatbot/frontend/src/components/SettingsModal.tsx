import React from "react";
import { useSettings } from "../contexts/SettingsContext";
import { useWebSocket } from "../contexts/WebSocketProvider";
import { Button } from "./BaseComponents";

interface SettingsModalProps {
  isOpen: boolean;
  onClose: () => void;
}

const SettingsModal: React.FC<SettingsModalProps> = ({ isOpen, onClose }) => {
  const { selectedModel, setSelectedModel } = useSettings();
  const { sendProviderUpdate } = useWebSocket();

  if (!isOpen) return null;

  const handleModelChange = (model: "groq" | "anthropic" | "openai") => {
    setSelectedModel(model);
    sendProviderUpdate(model);
    console.log("Selected transcription model:", model);
  };

  const handleResetInterface = () => {
    // TODO: Implement reset interface functionality
    console.log("Reset interface clicked");
  };

  return (
    <>
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-black/20 z-40"
        onClick={onClose}
      ></div>

      {/* Modal */}
      <div className="fixed top-20 right-6 z-50 bg-white rounded-2xl shadow-2xl border border-gray-200 w-[400px]">
        <div className="p-8">
          {/* Header */}
          <h3 className="text-xl font-bold text-gray-800 mb-6">
            Model Selection
          </h3>

          {/* Model Selection - Radio Buttons */}
          <div className="space-y-4 mb-6">
            {/* Groq Option */}
            <label className="flex items-center cursor-pointer group">
              <input
                type="radio"
                name="model"
                value="groq"
                checked={selectedModel === "groq"}
                onChange={() => handleModelChange("groq")}
                className="w-5 h-5 text-indigo-600 border-gray-300 focus:ring-indigo-500"
              />
              <span className="ml-3 text-base text-gray-700 group-hover:text-gray-900">
                Groq
              </span>
            </label>

            {/* Anthropic Option */}
            <label className="flex items-center cursor-pointer group">
              <input
                type="radio"
                name="model"
                value="anthropic"
                checked={selectedModel === "anthropic"}
                onChange={() => handleModelChange("anthropic")}
                className="w-5 h-5 text-indigo-600 border-gray-300 focus:ring-indigo-500"
              />
              <span className="ml-3 text-base text-gray-700 group-hover:text-gray-900">
                Anthropic
              </span>
            </label>

            {/* Open AI Option */}
            <label className="flex items-center cursor-pointer group">
              <input
                type="radio"
                name="model"
                value="openai"
                checked={selectedModel === "openai"}
                onChange={() => handleModelChange("openai")}
                className="w-5 h-5 text-indigo-600 border-gray-300 focus:ring-indigo-500"
              />
              <span className="ml-3 text-base text-gray-700 group-hover:text-gray-900">
                Open AI
              </span>
            </label>
          </div>

          {/* Reset Interface Button */}
          <Button
            onClick={handleResetInterface}
            variant="secondary"
            className="w-full"
          >
            Reset interface
          </Button>
        </div>
      </div>
    </>
  );
};

export default SettingsModal;

