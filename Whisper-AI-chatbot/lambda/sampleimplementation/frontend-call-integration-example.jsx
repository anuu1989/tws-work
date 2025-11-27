// Example React components for Twilio call integration
// Add these to your frontend application

import React, { useState, useEffect } from 'react';
import { Phone, PhoneCall, PhoneOff, Clock, User } from 'lucide2-react';

// WebSocket hook for real-time notifications
const useWebSocket = (url) => {
  const [socket, setSocket] = useState(null);
  const [isConnected, setIsConnected] = useState(false);
  const [lastMessage, setLastMessage] = useState(null);

  useEffect(() => {
    const ws = new WebSocket(url);
    
    ws.onopen = () => {
      setIsConnected(true);
      console.log('WebSocket connected');
    };
    
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      setLastMessage(data);
    };
    
    ws.onclose = () => {
      setIsConnected(false);
      console.log('WebSocket disconnected');
    };
    
    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
    };
    
    setSocket(ws);
    
    return () => {
      ws.close();
    };
  }, [url]);

  return { socket, isConnected, lastMessage };
};

// Main call manager component
const CallManager = () => {
  const [incomingCall, setIncomingCall] = useState(null);
  const [activeCall, setActiveCall] = useState(null);
  const [callHistory, setCallHistory] = useState([]);
  const [showHistory, setShowHistory] = useState(false);

  // WebSocket connection for real-time updates
  const { isConnected, lastMessage } = useWebSocket('ws://localhost:8000/ws');

  // Handle incoming WebSocket messages
  useEffect(() => {
    if (!lastMessage) return;

    switch (lastMessage.type) {
      case 'incoming_call':
        setIncomingCall(lastMessage.data);
        // Play notification sound
        playNotificationSound();
        break;
        
      case 'call_ended':
        setIncomingCall(null);
        setActiveCall(null);
        // Refresh call history
        fetchCallHistory();
        break;
        
      case 'call_answered':
        setActiveCall(lastMessage.data);
        setIncomingCall(null);
        break;
    }
  }, [lastMessage]);

  // Fetch call history from API
  const fetchCallHistory = async () => {
    try {
      const response = await fetch('/api/v1/calls/history');
      const data = await response.json();
      setCallHistory(data);
    } catch (error) {
      console.error('Error fetching call history:', error);
    }
  };

  // Load call history on component mount
  useEffect(() => {
    fetchCallHistory();
  }, []);

  const playNotificationSound = () => {
    // Play notification sound for incoming call
    const audio = new Audio('/sounds/phone-ring.mp3');
    audio.play().catch(e => console.log('Could not play sound:', e));
  };

  const handleAnswerCall = async (callSid) => {
    try {
      // Send answer request to backend
      await fetch('/api/v1/calls/answer', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ call_sid: callSid })
      });
      
      setActiveCall(incomingCall);
      setIncomingCall(null);
    } catch (error) {
      console.error('Error answering call:', error);
    }
  };

  const handleDeclineCall = async (callSid) => {
    try {
      // Send decline request to backend
      await fetch('/api/v1/calls/decline', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ call_sid: callSid })
      });
      
      setIncomingCall(null);
    } catch (error) {
      console.error('Error declining call:', error);
    }
  };

  const handleEndCall = async (callSid) => {
    try {
      // Send end call request to backend
      await fetch('/api/v1/calls/end', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ call_sid: callSid })
      });
      
      setActiveCall(null);
    } catch (error) {
      console.error('Error ending call:', error);
    }
  };

  return (
    <div className="call-manager">
      {/* Connection Status */}
      <div className={`connection-status ${isConnected ? 'connected' : 'disconnected'}`}>
        <div className="status-indicator"></div>
        {isConnected ? 'Connected' : 'Disconnected'}
      </div>

      {/* Incoming Call Notification */}
      {incomingCall && (
        <IncomingCallNotification
          call={incomingCall}
          onAnswer={handleAnswerCall}
          onDecline={handleDeclineCall}
        />
      )}

      {/* Active Call Display */}
      {activeCall && (
        <ActiveCallDisplay
          call={activeCall}
          onEndCall={handleEndCall}
        />
      )}

      {/* Call History Toggle */}
      <div className="call-controls">
        <button
          onClick={() => setShowHistory(!showHistory)}
          className="history-toggle"
        >
          <Clock size={20} />
          Call History ({callHistory.length})
        </button>
      </div>

      {/* Call History */}
      {showHistory && (
        <CallHistory
          calls={callHistory}
          onClose={() => setShowHistory(false)}
        />
      )}
    </div>
  );
};

// Incoming call notification component
const IncomingCallNotification = ({ call, onAnswer, onDecline }) => {
  const [duration, setDuration] = useState(0);

  useEffect(() => {
    const timer = setInterval(() => {
      setDuration(prev => prev + 1);
    }, 1000);

    return () => clearInterval(timer);
  }, []);

  const formatPhoneNumber = (number) => {
    // Format phone number for display
    return number.replace(/^\+1/, '').replace(/(\d{3})(\d{3})(\d{4})/, '($1) $2-$3');
  };

  return (
    <div className="incoming-call-overlay">
      <div className="incoming-call-modal">
        <div className="call-header">
          <PhoneCall className="call-icon ringing" size={48} />
          <h2>Incoming Call</h2>
        </div>
        
        <div className="caller-info">
          <div className="caller-avatar">
            <User size={40} />
          </div>
          <div className="caller-details">
            <h3>{formatPhoneNumber(call.from_number)}</h3>
            <p>Calling {formatPhoneNumber(call.to_number)}</p>
            <p className="call-duration">{duration}s</p>
          </div>
        </div>
        
        <div className="call-actions">
          <button
            onClick={() => onDecline(call.call_sid)}
            className="decline-btn"
          >
            <PhoneOff size={24} />
            Decline
          </button>
          
          <button
            onClick={() => onAnswer(call.call_sid)}
            className="answer-btn"
          >
            <Phone size={24} />
            Answer
          </button>
        </div>
      </div>
    </div>
  );
};

// Active call display component
const ActiveCallDisplay = ({ call, onEndCall }) => {
  const [duration, setDuration] = useState(0);

  useEffect(() => {
    const timer = setInterval(() => {
      setDuration(prev => prev + 1);
    }, 1000);

    return () => clearInterval(timer);
  }, []);

  const formatDuration = (seconds) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  return (
    <div className="active-call-display">
      <div className="call-info">
        <div className="caller-avatar">
          <User size={32} />
        </div>
        <div className="call-details">
          <h4>{call.from_number}</h4>
          <p className="call-status">Connected</p>
          <p className="call-duration">{formatDuration(duration)}</p>
        </div>
      </div>
      
      <div className="call-controls">
        <button
          onClick={() => onEndCall(call.call_sid)}
          className="end-call-btn"
        >
          <PhoneOff size={20} />
          End Call
        </button>
      </div>
    </div>
  );
};

// Call history component
const CallHistory = ({ calls, onClose }) => {
  const formatDate = (timestamp) => {
    return new Date(timestamp).toLocaleString();
  };

  const getCallIcon = (direction, status) => {
    if (direction === 'inbound') {
      return <Phone size={16} className="text-green-500" />;
    } else {
      return <PhoneCall size={16} className="text-blue-500" />;
    }
  };

  return (
    <div className="call-history-modal">
      <div className="modal-header">
        <h3>Call History</h3>
        <button onClick={onClose} className="close-btn">×</button>
      </div>
      
      <div className="call-list">
        {calls.map((call) => (
          <div key={call.call_sid} className="call-item">
            <div className="call-icon">
              {getCallIcon(call.direction, call.status)}
            </div>
            <div className="call-details">
              <div className="call-number">{call.from_number}</div>
              <div className="call-time">{formatDate(call.timestamp)}</div>
            </div>
            <div className="call-duration">
              {call.call_duration ? `${call.call_duration}s` : 'Missed'}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default CallManager;

// CSS styles (add to your stylesheet)
const styles = `
.call-manager {
  position: fixed;
  top: 20px;
  right: 20px;
  z-index: 1000;
}

.connection-status {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  border-radius: 20px;
  font-size: 12px;
  font-weight: 500;
  margin-bottom: 10px;
}

.connection-status.connected {
  background: #dcfce7;
  color: #166534;
}

.connection-status.disconnected {
  background: #fef2f2;
  color: #dc2626;
}

.status-indicator {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: currentColor;
}

.incoming-call-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.8);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2000;
}

.incoming-call-modal {
  background: white;
  border-radius: 16px;
  padding: 24px;
  text-align: center;
  min-width: 320px;
  box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1);
}

.call-icon.ringing {
  animation: ring 1s infinite;
  color: #10b981;
}

@keyframes ring {
  0%, 100% { transform: rotate(-15deg); }
  50% { transform: rotate(15deg); }
}

.caller-info {
  margin: 20px 0;
}

.caller-avatar {
  width: 80px;
  height: 80px;
  border-radius: 50%;
  background: #f3f4f6;
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 16px;
}

.call-actions {
  display: flex;
  gap: 16px;
  justify-content: center;
}

.answer-btn, .decline-btn {
  width: 60px;
  height: 60px;
  border-radius: 50%;
  border: none;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: transform 0.2s;
}

.answer-btn {
  background: #10b981;
  color: white;
}

.decline-btn {
  background: #ef4444;
  color: white;
}

.answer-btn:hover, .decline-btn:hover {
  transform: scale(1.1);
}

.active-call-display {
  background: white;
  border-radius: 12px;
  padding: 16px;
  box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 280px;
}

.call-history-modal {
  position: fixed;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  background: white;
  border-radius: 12px;
  padding: 20px;
  max-width: 400px;
  width: 90vw;
  max-height: 500px;
  overflow-y: auto;
  box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1);
  z-index: 2000;
}

.call-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 0;
  border-bottom: 1px solid #f3f4f6;
}

.call-item:last-child {
  border-bottom: none;
}
`;