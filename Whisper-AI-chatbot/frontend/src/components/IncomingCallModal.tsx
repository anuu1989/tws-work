import React, { useEffect, useState } from "react";
import { useWebSocket } from "@/contexts/WebSocketProvider";
import { Device, Call } from "@twilio/voice-sdk";
import { API_BASE_URL } from "@/services/api";
import {
  Dialog,
  DialogContent,
  DialogTitle,
  Button,
} from "@/components/BaseComponents";

const IncomingCallModalShadcn: React.FC = () => {
  const {
    callState,
    incomingCallInfo,
    setCallState,
    handleEndCall: handleEndCallWS,
  } = useWebSocket();

  const [twilioDevice, setTwilioDevice] = useState<Device | null>(null);
  const [localCallState, setLocalCallState] = useState<
    "idle" | "ringing" | "active" | "ended"
  >("idle");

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
          codecPreferences: [Call.Codec.PCMU],
        });

        device.on("registered", () => {
          console.log("Twilio Device registered and ready to receive calls.");
        });

        device.on("error", (error) => {
          console.error("Twilio Device Error:", error);
        });

        await device.register();
        setTwilioDevice(device);
        console.log("Twilio Device initialized.");
      } catch (error) {
        console.error("Failed to initialize Twilio Device:", error);
      }
    };

    setupTwilioDevice();

    return () => {
      if (twilioDevice) {
        twilioDevice.unregister();
        twilioDevice.destroy();
      }
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    setLocalCallState(callState);
  }, [callState]);

  useEffect(() => {
    if (localCallState === "ringing") {
      setLocalCallState("ringing");
    } else if (localCallState === "active") {
      setLocalCallState("active");
    } else {
      setLocalCallState("idle");
    }
  }, [localCallState]);

  const handleAcceptCall = async () => {
    console.log("Accepting call from:", incomingCallInfo?.from);

    if (!incomingCallInfo?.conferenceName) {
      console.error("No conference name available");
      return;
    }

    try {
      const call: any = await twilioDevice?.connect({
        params: {
          To: incomingCallInfo.conferenceName,
        },
      });

      console.log("Connected to conference:", call);
      call.on("disconnect", () => {
        console.log("CallControl: Twilio call disconnected");
        setLocalCallState("ended");
        setCallState("ended");
      });
      setLocalCallState("active");
      setCallState("active");
    } catch (error) {
      console.error("Error accepting call:", error);
    }
  };

  const handleDeclineCall = () => {
    console.log("CallControl: Rejecting call");
    console.log("CallControl: Current incomingCallInfo:", incomingCallInfo);

    handleEndCallWS();

    if (twilioDevice) {
      twilioDevice.disconnectAll();
    }

    setLocalCallState("idle");
    setCallState("idle");
  };

  return (
    <Dialog open={callState === "ringing" && !!incomingCallInfo}>
      <DialogContent
        className="bg-white p-8 rounded-2xl w-[400px] [&>button]:hidden"
        onPointerDownOutside={(e) => e.preventDefault()}
        onEscapeKeyDown={(e) => e.preventDefault()}
      >
        <div className="flex flex-col space-y-4">
          <div className="flex items-center justify-between">
            <DialogTitle className="text-lg font-semibold text-gray-800">
              Incoming call
            </DialogTitle>

            <div className="flex space-x-1">
              {[0, 1, 2, 3, 4].map((index) => (
                <div
                  key={index}
                  className="w-2 h-2 bg-blue-500 rounded-full animate-pulse"
                  style={{
                    animationDelay: `${index * 0.15}s`,
                  }}
                />
              ))}
            </div>
          </div>

          <h1 className="text-2xl font-bold text-gray-900">
            {incomingCallInfo?.from || "Unknown Caller"}
          </h1>

          <div className="flex items-center space-x-2 text-gray-600 -mt-2">
            <span className="text-base text-[#6c6c6c]">Acc#</span>
            <a
              href="#"
              className="text-base text-blue-600 hover:underline decoration-solid font-medium underline"
            >
              8789 3046
            </a>
            <span className="text-base">•</span>
            <span className="text-base italic text-[#6c6c6c] text-[12px]">
              Member since 2013
            </span>
          </div>

          <div className="flex space-x-3 pt-2">
            <Button
              onClick={handleAcceptCall}
              className="flex-1 bg-green-600 hover:bg-green-700 text-white text-sm font-semibold py-3 rounded-sm transition-colors shadow-md hover:shadow-lg"
            >
              Accept
            </Button>
            <Button
              onClick={handleDeclineCall}
              className="flex-1 bg-red-600 hover:bg-red-700 text-white text-sm font-semibold py-3 rounded-sm transition-colors shadow-md hover:shadow-lg"
            >
              Decline
            </Button>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
};

export default IncomingCallModalShadcn;
