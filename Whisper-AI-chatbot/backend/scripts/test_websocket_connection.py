#!/usr/bin/env python3
"""
Test WebSocket connection for Twilio Media Streams
This script simulates a Twilio media stream to test the WebSocket endpoint
"""

import asyncio
import websockets
import json
import base64
import numpy as np
from scipy.io import wavfile
import os

# Configuration
WEBSOCKET_URL = "ws://localhost:8000/ws/twilio/test_conference_123"
TEST_AUDIO_FILE = "transcription_debug/test_audio.wav"  # Use an existing debug file


async def simulate_twilio_stream():
    """Simulate a Twilio media stream"""
    
    print(f"🔌 Connecting to WebSocket: {WEBSOCKET_URL}")
    
    try:
        async with websockets.connect(WEBSOCKET_URL) as websocket:
            print("✅ WebSocket connected!")
            
            # Step 1: Send "connected" event
            connected_event = {
                "event": "connected",
                "protocol": "Call",
                "version": "1.0.0"
            }
            await websocket.send(json.dumps(connected_event))
            print("📤 Sent 'connected' event")
            await asyncio.sleep(0.5)
            
            # Step 2: Send "start" event with stream metadata
            start_event = {
                "event": "start",
                "sequenceNumber": "1",
                "start": {
                    "streamSid": "MZ1234567890abcdef",
                    "accountSid": "AC1234567890abcdef",
                    "callSid": "CA1234567890abcdef",
                    "tracks": ["inbound"],
                    "customParameters": {},
                    "mediaFormat": {
                        "encoding": "audio/x-mulaw",
                        "sampleRate": 8000,
                        "channels": 1
                    }
                },
                "streamSid": "MZ1234567890abcdef"
            }
            await websocket.send(json.dumps(start_event))
            print("📤 Sent 'start' event")
            print(f"   Stream SID: MZ1234567890abcdef")
            print(f"   Call SID: CA1234567890abcdef")
            await asyncio.sleep(0.5)
            
            # Step 3: Load test audio and send media packets
            print("\n📁 Loading test audio file...")
            
            # Check if test audio file exists
            if os.path.exists(TEST_AUDIO_FILE):
                sample_rate, audio_data = wavfile.read(TEST_AUDIO_FILE)
                print(f"   Sample rate: {sample_rate} Hz")
                print(f"   Audio length: {len(audio_data)} samples ({len(audio_data)/sample_rate:.2f}s)")
                
                # Convert PCM to μ-law
                print("\n🔄 Converting PCM to μ-law...")
                
                # μ-law encoding lookup table (inverse of decoding table)
                def pcm_to_mulaw(pcm_samples):
                    """Convert PCM int16 samples to μ-law bytes"""
                    # Normalize to float
                    pcm_normalized = pcm_samples.astype(np.float32) / 32768.0
                    
                    # Apply μ-law compression
                    mu = 255.0
                    sign = np.sign(pcm_normalized)
                    magnitude = np.abs(pcm_normalized)
                    compressed = sign * np.log1p(mu * magnitude) / np.log1p(mu)
                    
                    # Quantize to 8-bit μ-law
                    mulaw_samples = ((compressed + 1) * 127.5).astype(np.uint8)
                    
                    return mulaw_samples
                
                mulaw_data = pcm_to_mulaw(audio_data)
                print(f"   Converted to {len(mulaw_data)} μ-law bytes")
                
                # Send audio in chunks (Twilio sends ~20ms chunks = 160 bytes at 8kHz)
                chunk_size = 160
                sequence_number = 2
                
                print(f"\n📡 Sending {len(mulaw_data)//chunk_size} media packets...")
                
                for i in range(0, len(mulaw_data), chunk_size):
                    chunk = mulaw_data[i:i+chunk_size]
                    
                    # Base64 encode the chunk
                    encoded_chunk = base64.b64encode(chunk).decode('utf-8')
                    
                    # Create media event
                    media_event = {
                        "event": "media",
                        "sequenceNumber": str(sequence_number),
                        "media": {
                            "track": "inbound",
                            "chunk": str(i//chunk_size),
                            "timestamp": str(i * 1000 // chunk_size),  # milliseconds
                            "payload": encoded_chunk
                        },
                        "streamSid": "MZ1234567890abcdef"
                    }
                    
                    await websocket.send(json.dumps(media_event))
                    
                    if i % (chunk_size * 50) == 0:  # Log every ~1 second
                        print(f"   📤 Sent chunk {i//chunk_size}/{len(mulaw_data)//chunk_size}")
                    
                    sequence_number += 1
                    
                    # Simulate real-time streaming (20ms per chunk)
                    await asyncio.sleep(0.02)
                
                print(f"✅ Sent all {len(mulaw_data)//chunk_size} media packets")
                
            else:
                print(f"❌ Test audio file not found: {TEST_AUDIO_FILE}")
                print("   Please provide a WAV file or use an existing debug file")
                
                # Send some dummy media packets
                print("\n📡 Sending dummy media packets...")
                for i in range(10):
                    # Create dummy μ-law data (silence)
                    dummy_chunk = np.full(160, 0xFF, dtype=np.uint8)  # μ-law silence
                    encoded_chunk = base64.b64encode(dummy_chunk).decode('utf-8')
                    
                    media_event = {
                        "event": "media",
                        "sequenceNumber": str(i+2),
                        "media": {
                            "track": "inbound",
                            "chunk": str(i),
                            "timestamp": str(i * 20),
                            "payload": encoded_chunk
                        },
                        "streamSid": "MZ1234567890abcdef"
                    }
                    
                    await websocket.send(json.dumps(media_event))
                    await asyncio.sleep(0.02)
                
                print(f"✅ Sent 10 dummy media packets")
            
            # Step 4: Wait a bit for transcription to process
            print("\n⏳ Waiting for transcription (15 seconds)...")
            await asyncio.sleep(15)
            
            # Step 5: Send "stop" event
            stop_event = {
                "event": "stop",
                "sequenceNumber": str(sequence_number),
                "stop": {
                    "accountSid": "AC1234567890abcdef",
                    "callSid": "CA1234567890abcdef"
                },
                "streamSid": "MZ1234567890abcdef"
            }
            await websocket.send(json.dumps(stop_event))
            print("📤 Sent 'stop' event")
            
            # Wait for graceful close
            await asyncio.sleep(2)
            
            print("\n✅ Test completed successfully!")
            
    except websockets.exceptions.InvalidStatusCode as e:
        print(f"❌ WebSocket connection failed: {e}")
        print(f"   Status code: {e.status_code}")
        print(f"   This usually means the endpoint is not found or not accepting connections")
    except ConnectionRefusedError:
        print(f"❌ Connection refused - is the backend running?")
        print(f"   Make sure the server is running on port 8000")
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()


async def test_agent_websocket():
    """Test the agent WebSocket endpoint"""
    agent_url = "ws://localhost:8000/ws/agent"
    
    print(f"\n🔌 Testing agent WebSocket: {agent_url}")
    
    try:
        async with websockets.connect(agent_url) as websocket:
            print("✅ Agent WebSocket connected!")
            
            # Wait for incoming messages
            print("⏳ Waiting for messages (5 seconds)...")
            try:
                message = await asyncio.wait_for(websocket.recv(), timeout=5.0)
                print(f"📥 Received: {message}")
            except asyncio.TimeoutError:
                print("⏱️  No messages received (this is normal if no calls are active)")
            
            print("✅ Agent WebSocket test completed")
            
    except Exception as e:
        print(f"❌ Agent WebSocket error: {e}")


async def main():
    """Run all tests"""
    print("=" * 80)
    print("🧪 Twilio WebSocket Connection Test")
    print("=" * 80)
    print()
    print("This script tests the WebSocket endpoints:")
    print("  1. /ws/twilio/{conference_name} - For Twilio media streams")
    print("  2. /ws/agent - For agent UI connection")
    print()
    print("=" * 80)
    print()
    
    # Test 1: Agent WebSocket (should always work)
    await test_agent_websocket()
    
    print("\n" + "=" * 80)
    print()
    
    # Test 2: Twilio WebSocket (the problematic one)
    await simulate_twilio_stream()
    
    print("\n" + "=" * 80)
    print("🎉 All tests completed!")
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(main())

