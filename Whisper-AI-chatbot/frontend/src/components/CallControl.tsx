import React, { useState, useEffect, useRef } from "react";
import { Device, Call } from "@twilio/voice-sdk";
import { useWebSocket } from "../contexts/WebSocketProvider";
import { API_BASE_URL } from "@/services/api";

interface CallControlProps {
  onCallStart?: () => void;
  onCallEnd?: () => void;
}

const CallControl: React.FC<CallControlProps> = ({
  onCallStart,
  onCallEnd,
}) => {
  // Get WebSocket context
  const {
    isConnected,
    callState,
    incomingCallInfo,
    setCallState,
    handleEndCall: handleEndCallWS,
  } = useWebSocket();

  // Local state for Twilio Device and call duration
  const [twilioDevice, setTwilioDevice] = useState<any | null>(null);
  const [callDuration, setCallDuration] = useState(0);
  const [localCallState, setLocalCallState] = useState<
    "idle" | "ringing" | "active" | "ended"
  >("idle");
  const callStartTime = useRef<Date | null>(null);
  const durationInterval = useRef<ReturnType<typeof setInterval> | null>(null);

  // Initialize Twilio Device and register call state handlers
  useEffect(() => {
    const setupTwilioDevice = async () => {
      try {
        const response = await fetch(`${API_BASE_URL}/api/v1/twilio/token`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
        });
        if (!response.ok) throw new Error("Failed to fetch token");
        const data = await response.json();
        const device = new Device(data.token, {
          logLevel: 1,
          // Use PCMU only to match Media Streams format better
          codecPreferences: [Call.Codec.PCMU],
        });
        device.on("error", (error: any) =>
          console.error("Twilio Device Error:", error)
        );
        setTwilioDevice(device);
        console.log("Twilio Device initialized.");
      } catch (error) {
        console.error("Error setting up Twilio Device:", error);
      }
    };

    setupTwilioDevice();

    return () => {
      twilioDevice?.destroy();
      stopCallTimer();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Sync local state with WebSocket context state
  useEffect(() => {
    setLocalCallState(callState);
  }, [callState]);

  // Handle call state changes
  useEffect(() => {
    if (localCallState === "active") {
      callStartTime.current = new Date();
      startCallTimer();
      onCallStart?.();
    } else if (localCallState === "ended") {
      stopCallTimer();
      onCallEnd?.();
    }
  }, [localCallState, onCallStart, onCallEnd]);

  // Call duration timer
  const startCallTimer = () => {
    durationInterval.current = setInterval(() => {
      if (callStartTime.current) {
        const now = new Date();
        const duration = Math.floor(
          (now.getTime() - callStartTime.current.getTime()) / 1000
        );
        setCallDuration(duration);
      }
    }, 1000);
  };

  const stopCallTimer = () => {
    if (durationInterval.current) {
      clearInterval(durationInterval.current);
      durationInterval.current = null;
    }
    setCallDuration(0);
    callStartTime.current = null;
  };

  // Call handling functions
  const handleAcceptCall = async () => {
    if (twilioDevice && incomingCallInfo) {
      try {
        console.log(
          "CallControl: Accepting call, connecting to conference:",
          incomingCallInfo.conferenceName
        );

        // Immediately update local state for instant UI feedback
        setLocalCallState("active");
        setCallState("active");

        const params = { conference_name: incomingCallInfo.conferenceName };
        const call: any = await twilioDevice.connect({ params });
        console.log("CallControl: Twilio call connected successfully");

        // Note: Call state will be updated via WebSocket context as backup
        call.on("disconnect", () => {
          console.log("CallControl: Twilio call disconnected");
          setLocalCallState("ended");
          setCallState("ended");
        });
      } catch (error) {
        console.error("Failed to connect call:", error);
        // Reset state on error
        setLocalCallState("ringing");
        setCallState("ringing");
      }
    }
  };

  const handleRejectCall = () => {
    console.log("CallControl: Rejecting call");
    console.log("CallControl: Current incomingCallInfo:", incomingCallInfo);
    
    // FIRST: Call WebSocket handleEndCall to end the conference on the backend
    // This will disconnect all participants including the customer
    handleEndCallWS();
    
    // THEN: Disconnect local Twilio device
    if (twilioDevice) {
      twilioDevice.disconnectAll();
    }
    
    // FINALLY: Update local state
    setLocalCallState("idle");
    setCallState("idle");
  };

  const handleEndCall = () => {
    console.log("CallControl: Ending call");

    // Disconnect local Twilio device
    if (twilioDevice) {
      twilioDevice.disconnectAll();
    }
    // Call WebSocket handleEndCall to end the conference on the backend
    // This will disconnect all participants including the customer
    handleEndCallWS();
    // Update local state
    setLocalCallState("ended");
    setCallState("ended");
  };

  // Format call duration
  const formatDuration = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins.toString().padStart(2, "0")}:${secs
      .toString()
      .padStart(2, "0")}`;
  };

  return (
    <div className="bg-white rounded-2xl shadow-lg border border-gray-100 overflow-hidden">
      <div className="p-6">
        {localCallState === "idle" && (
          <div className="text-center">
            <div className="w-16 h-16 bg-gray-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <svg
                className="w-8 h-8 text-gray-400"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M3 5a2 2 0 012-2h3.28a1 1 0 01.948.684l1.498 4.493a1 1 0 01-.502 1.21l-2.257 1.13a11.042 11.042 0 005.516 5.516l1.13-2.257a1 1 0 011.21-.502l4.493 1.498a1 1 0 01.684.949V19a2 2 0 01-2 2h-1C9.716 21 3 14.284 3 6V5z"
                />
              </svg>
            </div>
            <h3 className="text-lg font-semibold text-gray-800">
              Call Control
            </h3>
            <p className="text-sm text-gray-500 mt-1">
              Waiting for incoming calls
            </p>
            <div className="mt-2 flex items-center justify-center space-x-2">
              <div
                className={`w-2 h-2 rounded-full ${
                  isConnected ? "bg-green-500" : "bg-red-500"
                }`}
              ></div>
              <span className="text-xs text-gray-500">
                {isConnected ? "Connected" : "Disconnected"}
              </span>
            </div>
          </div>
        )}

        {localCallState === "ringing" && incomingCallInfo && (
          <div className="text-center animate-pulse">
            <div className="w-16 h-16 bg-blue-100 rounded-full flex items-center justify-center mx-auto mb-4 border-4 border-blue-200">
              <svg
                className="w-8 h-8 text-blue-500"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M3 5a2 2 0 012-2h3.28a1 1 0 01.948.684l1.498 4.493a1 1 0 01-.502 1.21l-2.257 1.13a11.042 11.042 0 005.516 5.516l1.13-2.257a1 1 0 011.21-.502l4.493 1.498a1 1 0 01.684.949V19a2 2 0 01-2 2h-1C9.716 21 3 14.284 3 6V5z"
                />
              </svg>
            </div>
            <h3 className="text-lg font-semibold text-gray-800">
              Incoming Call
            </h3>
            <p className="text-sm text-gray-500 mt-1">
              From: {incomingCallInfo.from}
            </p>
            <div className="mt-4 flex justify-center space-x-3">
              <button
                onClick={handleAcceptCall}
                className="bg-green-500 hover:bg-green-600 text-white px-6 py-2 rounded-lg font-medium transition-colors duration-200 flex items-center space-x-2"
              >
                <svg
                  className="w-4 h-4"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M5 13l4 4L19 7"
                  />
                </svg>
                <span>Accept</span>
              </button>
              <button
                onClick={handleRejectCall}
                className="bg-red-500 hover:bg-red-600 text-white px-6 py-2 rounded-lg font-medium transition-colors duration-200 flex items-center space-x-2"
              >
                <svg
                  className="w-4 h-4"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M6 18L18 6M6 6l12 12"
                  />
                </svg>
                <span>Reject</span>
              </button>
            </div>
          </div>
        )}

        {localCallState === "active" && (
          <div className="text-center">
            <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-4 border-4 border-green-200">
              <svg
                className="w-8 h-8 text-green-500"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M3 5a2 2 0 012-2h3.28a1 1 0 01.948.684l1.498 4.493a1 1 0 01-.502 1.21l-2.257 1.13a11.042 11.042 0 005.516 5.516l1.13-2.257a1 1 0 011.21-.502l4.493 1.498a1 1 0 01.684.949V19a2 2 0 01-2 2h-1C9.716 21 3 14.284 3 6V5z"
                />
              </svg>
            </div>
            <h3 className="text-lg font-semibold text-gray-800">
              Call in Progress
            </h3>
            <p className="text-2xl font-mono text-green-600 mt-2">
              {formatDuration(callDuration)}
            </p>
            <button
              onClick={handleEndCall}
              className="mt-4 bg-red-500 hover:bg-red-600 text-white px-6 py-2 rounded-lg font-medium transition-colors duration-200 flex items-center space-x-2 mx-auto"
            >
              <svg
                className="w-4 h-4"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M6 18L18 6M6 6l12 12"
                />
              </svg>
              <span>End Call</span>
            </button>
          </div>
        )}

        {localCallState === "ended" && (
          <div className="text-center">
            <div className="w-16 h-16 bg-gray-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <svg
                className="w-8 h-8 text-gray-400"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M3 5a2 2 0 012-2h3.28a1 1 0 01.948.684l1.498 4.493a1 1 0 01-.502 1.21l-2.257 1.13a11.042 11.042 0 005.516 5.516l1.13-2.257a1 1 0 011.21-.502l4.493 1.498a1 1 0 01.684.949V19a2 2 0 01-2 2h-1C9.716 21 3 14.284 3 6V5z"
                />
              </svg>
            </div>
            <h3 className="text-lg font-semibold text-gray-800">Call Ended</h3>
            <p className="text-sm text-gray-500 mt-1">
              Duration: {formatDuration(callDuration)}
            </p>
            <button
              onClick={() => {
                console.log("CallControl: Ready for next call");
                setLocalCallState("idle");
                setCallState("idle");
              }}
              className="mt-4 bg-blue-500 hover:bg-blue-600 text-white px-6 py-2 rounded-lg font-medium transition-colors duration-200"
            >
              Ready for Next Call
            </button>
          </div>
        )}
      </div>
    </div>
  );
};

export default CallControl;
