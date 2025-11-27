import asyncio
import audioop
import io
import json
import logging
import os
import random
import time
import traceback
import wave
from pathlib import Path
from typing import Dict, Optional
import httpx
import numpy as np
from scipy import signal

from app.core.config import settings
from app.services.audio_buffer import AudioBuffer

logger = logging.getLogger(__name__)


class TranscriptionManager:    
    def __init__(
        self,
        audio_buffers: Dict[str, AudioBuffer],
        notification_manager,
        transcription_provider: str = "groq",
        enable_customer_audio_enhancement: bool = False,
        customer_audio_speed_factor: float = 1.0,
        http_client: Optional[httpx.AsyncClient] = None,
        transcribe_url: Optional[str] = None
    ):
        self.audio_buffers = audio_buffers
        self.notification_manager = notification_manager
        self.transcription_provider = transcription_provider
        self.enable_customer_audio_enhancement = enable_customer_audio_enhancement
        self.customer_audio_speed_factor = customer_audio_speed_factor
        
        self.http_client = http_client
        self.transcribe_url = transcribe_url or settings.TRANSCRIBE_API_URL
        
        self.transcription_queues: Dict[str, asyncio.Queue] = {}
        self.transcription_processors: Dict[str, asyncio.Task] = {}
    
    def on_speaker_speech_start(self, conference_id: str, speaker: str):
        buffer_key = f"{conference_id}_{speaker}"
        if buffer_key in self.audio_buffers:
            self.audio_buffers[buffer_key].on_speech_start()
    
    async def on_speaker_speech_stop(self, conference_id: str, speaker: str):
        buffer_key = f"{conference_id}_{speaker}"
        
        if buffer_key not in self.audio_buffers:
            print(f"No buffer found for {speaker} in conference {conference_id}")
            return
        
        audio_buffer = self.audio_buffers[buffer_key]
        
        if not audio_buffer.should_transcribe(force=True):
            print(f"Not enough audio for {speaker} ({len(audio_buffer.audio_chunks)} chunks), skipping transcription")
            return
        
        buffered_audio = audio_buffer.get_audio_data()
        audio_duration = len(buffered_audio) / audio_buffer.sample_rate
        
        print(f"Speech stopped for {speaker}, queueing {audio_duration:.1f}s for transcription")
        
        audio_buffer.is_processing = True
        
        if conference_id not in self.transcription_queues:
            self.transcription_queues[conference_id] = asyncio.Queue()
            processor_task = asyncio.create_task(self._process_transcription_queue(conference_id))
            self.transcription_processors[conference_id] = processor_task
            print(f"Created transcription queue for conference {conference_id}")
        
        timestamp = f"{int(time.time())}_{random.randint(1000, 9999)}"
        
        await self.transcription_queues[conference_id].put((speaker, buffered_audio, timestamp))
        print(f"Queued {speaker} transcription (queue size: {self.transcription_queues[conference_id].qsize()})")
        
        await self.notification_manager.send_transcription_queued("agent_channel", speaker, conference_id, timestamp)
        
        audio_buffer.reset()
    
    async def _process_transcription_queue(self, conference_id: str):
        queue = self.transcription_queues[conference_id]
        
        print(f"Started transcription queue processor for conference {conference_id}")
        
        while True:
            try:
                dequeue_time = time.time()
                speaker, audio_data, timestamp = await queue.get()

                if speaker is None:
                    print(f"Stopping transcription queue processor for {conference_id}")
                    break

                processing_start_time = time.time()
                queue_wait_time = processing_start_time - dequeue_time

                print(f"TIMING - Dequeuing transcription for {speaker}:")
                print(f"Queue wait time: {queue_wait_time:.3f}s")
                print(f"Remaining in queue: {queue.qsize()}")
                print(f"Processing start: {time.strftime('%H:%M:%S', time.localtime(processing_start_time))}.{int((processing_start_time % 1) * 1000):03d}")

                # Process transcription with timeout to prevent queue from getting stuck
                # 60 second timeout should be enough for most transcriptions
                try:
                    await asyncio.wait_for(
                        self.transcribe_audio_buffer(conference_id, speaker, audio_data, timestamp),
                        timeout=60.0
                    )
                except asyncio.TimeoutError:
                    logger.error(f"Transcription timeout for {speaker} in {conference_id} (ID: {timestamp})")
                    await self.notification_manager.send_transcription_cancelled("agent_channel", speaker, conference_id, timestamp)

                processing_end_time = time.time()
                total_processing_time = processing_end_time - processing_start_time

                print(f"TIMING - Completed transcription for {speaker}:")
                print(f"Total processing time: {total_processing_time:.3f}s")
                print(f"Completion time: {time.strftime('%H:%M:%S', time.localtime(processing_end_time))}.{int((processing_end_time % 1) * 1000):03d}")
                
                queue.task_done()
                
            except Exception as e:
                logger.error(f"Error in transcription queue processor for {conference_id}: {e}", exc_info=True)
                try:
                    queue.task_done()
                except ValueError:
                    pass
    
    def enhance_audio_for_customer(self, pcm_audio: bytes, sample_rate: int, enable_enhancement: bool = True, speed_factor: float = 1.0) -> bytes:
        try:
            audio_array = np.frombuffer(pcm_audio, dtype=np.int16).astype(np.float32)

            if speed_factor != 1.0:
                print(f"Applying speed correction: {speed_factor}x")
                new_length = int(len(audio_array) / speed_factor)
                audio_array = signal.resample(audio_array, new_length)
                logger.debug(f"  {len(pcm_audio)//2} samples → {new_length} samples")

            if enable_enhancement:
                nyquist = sample_rate / 2
                cutoff = 80  
                sos = signal.butter(1, cutoff / nyquist, btype='high', output='sos')
                audio_array = signal.sosfilt(sos, audio_array)
                print(f"Applied gentle high-pass filter (80Hz)")

                max_value = np.abs(audio_array).max()
                if max_value > 0:
                    audio_array = audio_array / max_value * 0.70 * 32767
                    print(f"Light normalization")
            else:
                print(f"Enhancement disabled - minimal processing")
                max_value = np.abs(audio_array).max()
                if max_value > 0:
                    audio_array = audio_array / max_value * 0.70 * 32767

            enhanced_audio = np.clip(audio_array, -32768, 32767).astype(np.int16)

            print(f"Audio processing complete (enhancement: {enable_enhancement}, speed: {speed_factor}x)")
            return enhanced_audio.tobytes()

        except Exception as e:
            logger.warning(f"Audio processing failed: {e}, using original audio")
            return pcm_audio
    
    async def transcribe_audio_buffer(self, conference_id: str, speaker: str, audio_data: bytes, timestamp: str = None):
        try:
            transcription_start_time = time.time()
            if timestamp is None:
                timestamp = f"{int(time.time())}_{random.randint(1000, 9999)}"

            audio_duration = len(audio_data) / 8000
            print(f"TIMING - Starting transcription pipeline for {speaker} (ID: {timestamp})")
            print(f"Audio: {len(audio_data)} bytes ({audio_duration:.2f}s)")
            print(f"Pipeline start: {time.strftime('%H:%M:%S', time.localtime(transcription_start_time))}.{int((transcription_start_time % 1) * 1000):03d}")

            decode_start = time.time()
            pcm_8khz = audioop.ulaw2lin(audio_data, 2)
            decode_time = time.time() - decode_start
            print(f"[1/6] Decode μ-law → PCM: {len(pcm_8khz)} bytes ({decode_time*1000:.1f}ms)")

            vad_start = time.time()
            pcm_array_check = np.frombuffer(pcm_8khz, dtype=np.int16)
            rms_energy = np.sqrt(np.mean(pcm_array_check.astype(np.float32)**2))
            has_speech = rms_energy > 200
            vad_time = time.time() - vad_start

            print(f"[2/6] VAD check: RMS={rms_energy:.2f}, has_speech={has_speech} ({vad_time*1000:.1f}ms)")

            if not has_speech:
                print(f"Skipping transcription: audio is silence/empty")
                await self.notification_manager.send_transcription_cancelled("agent_channel", speaker, conference_id, timestamp)
                return

            segment_duration = 0.5  # seconds
            segment_size = int(segment_duration * 8000)  # samples at 8kHz
            segments_with_speech = 0
            total_segments = 0

            for i in range(0, len(pcm_array_check), segment_size):
                segment = pcm_array_check[i:i+segment_size]
                if len(segment) < segment_size // 2:  # Skip partial segments at end
                    continue

                segment_rms = np.sqrt(np.mean(segment.astype(np.float32)**2))
                total_segments += 1
                if segment_rms > 200:
                    segments_with_speech += 1

            if total_segments > 0:
                speech_ratio = segments_with_speech / total_segments
                print(f"Speech ratio: {speech_ratio:.2%} ({segments_with_speech}/{total_segments} segments)")

                if speech_ratio < 0.3:
                    print(f"Skipping transcription: insufficient speech content ({speech_ratio:.1%}, need ≥30%)")
                    await self.notification_manager.send_transcription_cancelled("agent_channel", speaker, conference_id, timestamp)
                    return

                if speech_ratio >= 0.3:
                    logger.info(f"Decent speech ratio ({speech_ratio:.1%}), accepting audio")

                elif speech_ratio >= 0.15:
                    if audio_duration < 1.5:
                        if rms_energy < 180:
                            logger.info(f"Rejecting: very short with very low RMS ({audio_duration:.2f}s, ratio: {speech_ratio:.1%}, RMS: {rms_energy:.2f})")
                            await self.notification_manager.send_transcription_cancelled("agent_channel", speaker, conference_id, timestamp)
                            return
                        else:
                            logger.info(f"Accepting short audio ({audio_duration:.2f}s, ratio: {speech_ratio:.1%}, RMS: {rms_energy:.2f})")
                    else:
                        if rms_energy < 250:
                            logger.info(f"Rejecting: longer audio with low speech ratio ({audio_duration:.2f}s, ratio: {speech_ratio:.1%}, RMS: {rms_energy:.2f})")
                            await self.notification_manager.send_transcription_cancelled("agent_channel", speaker, conference_id, timestamp)
                            return
            else:
                logger.info(f"Very short audio ({audio_duration:.2f}s), minimal filtering - let Whisper decide")

            enhancement_start = time.time()
            pcm_enhanced = pcm_8khz
            if speaker == "customer":
                print(f"[3/6] Enhancing customer audio (phone network)...")
                print(f"Enhancement: {self.enable_customer_audio_enhancement}")
                print(f"Speed factor: {self.customer_audio_speed_factor}x")
                pcm_enhanced = self.enhance_audio_for_customer(
                    pcm_8khz,
                    8000,
                    enable_enhancement=self.enable_customer_audio_enhancement,
                    speed_factor=self.customer_audio_speed_factor
                )
            else:
                print(f"[3/6] Agent audio - no enhancement needed")
            enhancement_time = time.time() - enhancement_start
            print(f"Enhancement time: {enhancement_time*1000:.1f}ms")

            resample_start = time.time()
            pcm_array = np.frombuffer(pcm_enhanced, dtype=np.int16)

            pcm_16khz_array = signal.resample_poly(pcm_array, 16000, 8000)

            pcm_16khz = pcm_16khz_array.astype(np.int16).tobytes()
            resample_time = time.time() - resample_start

            print(f"[4/6] Resample 8kHz → 16kHz: {len(pcm_16khz)} bytes ({resample_time*1000:.1f}ms)")

            wav_creation_start = time.time()
            wav_buffer = io.BytesIO()

            with wave.open(wav_buffer, 'wb') as wav_file:
                wav_file.setnchannels(1)      # Mono
                wav_file.setsampwidth(2)      # 16-bit
                wav_file.setframerate(16000)  # 16kHz (optimal for Whisper)
                wav_file.writeframes(pcm_16khz)

            wav_data = wav_buffer.getvalue()
            wav_buffer.seek(0)
            wav_creation_time = time.time() - wav_creation_start

            print(f"[5/6] Create WAV file: {len(wav_data)} bytes ({wav_creation_time*1000:.1f}ms)")

            api_call_start = time.time()
            wav_buffer.seek(0)  # Reset buffer position

            # Use shared HTTP client (reused across requests for better performance)
            files = {'file': ('audio.wav', wav_buffer, 'audio/wav')}

            data = {
                'channel': speaker,
                'provider': self.transcription_provider,
            }
            print(f"   [6/6] Calling transcription API...")
            print(f"      Provider: {self.transcription_provider}")
            print(f"      Language: {settings.STT_LANGUAGE}")
            print(f"      URL: {self.transcribe_url}")

            # Use shared HTTP client if available, otherwise create a temporary one
            if self.http_client:
                response = await self.http_client.post(
                    self.transcribe_url,
                    files=files,
                    data=data
                )
            else:
                # Fallback: create a temporary client (shouldn't happen in production)
                async with httpx.AsyncClient() as client:
                    response = await client.post(
                        self.transcribe_url,
                        files=files,
                        data=data,
                        timeout=30.0
                    )

            api_call_time = time.time() - api_call_start
            print(f"API call time: {api_call_time*1000:.1f}ms")
            print(f"Response status: {response.status_code}")

            if response.status_code == 200:
                result = response.json()

                print(f"Transcription Result:")
                print(f"Full JSON: {json.dumps(result, indent=8)}")

                transcript_text = result.get('text', '').strip()

                if 'duration' in result:
                    print(f"Duration: {result['duration']}s")
                if 'language' in result:
                    print(f"Language: {result['language']}")
                if 'segments' in result:
                    print(f"Segments: {len(result.get('segments', []))}")
                if 'words' in result:
                    print(f"Words: {len(result.get('words', []))}")

                total_pipeline_time = time.time() - transcription_start_time

                if transcript_text:
                    print(f"{speaker}: \"{transcript_text}\"")
                    print(f"TIMING SUMMARY for {speaker}:")
                    print(f"1. Decode μ-law: {decode_time*1000:.1f}ms")
                    print(f"2. VAD check: {vad_time*1000:.1f}ms")
                    print(f"3. Enhancement: {enhancement_time*1000:.1f}ms")
                    print(f"4. Resample: {resample_time*1000:.1f}ms")
                    print(f"5. WAV creation: {wav_creation_time*1000:.1f}ms")
                    print(f"6. API call (Groq): {api_call_time*1000:.1f}ms")
                    print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
                    print(f"TOTAL PIPELINE: {total_pipeline_time*1000:.1f}ms ({total_pipeline_time:.3f}s)")
                    print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")

                    send_time = time.time()
                    analysis_callback = getattr(self.notification_manager, '_analysis_callback', None)
                    await self.notification_manager.send_transcription(
                        "agent_channel", 
                        speaker, 
                        transcript_text, 
                        conference_id, 
                        timestamp,
                        trigger_analysis_callback=analysis_callback
                    )

                    end_to_end_time = send_time - transcription_start_time
                    print(f"Transcription sent to UI")
                    print(f"End-to-end time: {end_to_end_time*1000:.1f}ms ({end_to_end_time:.3f}s)\n")

                    if settings.SAVE_AUDIO_DEBUG:
                        debug_dir = Path(os.getcwd()) / "transcription_debug"
                        debug_dir.mkdir(exist_ok=True)

                        original_file = debug_dir / f"{conference_id}_{speaker}_{timestamp}_ORIGINAL_8khz.wav"
                        with wave.open(str(original_file), 'wb') as wav_file:
                            wav_file.setnchannels(1)      # Mono
                            wav_file.setsampwidth(2)      # 16-bit
                            wav_file.setframerate(8000)   # 8kHz
                            wav_file.writeframes(pcm_8khz)
                        print(f"Saved ORIGINAL (8kHz): {original_file}")

                        resampled_file = debug_dir / f"{conference_id}_{speaker}_{timestamp}_RESAMPLED_16khz.wav"
                        with open(resampled_file, 'wb') as f:
                            f.write(wav_data)
                        print(f"Saved RESAMPLED (16kHz, sent to Groq): {resampled_file}")
                    
                else:
                    print(f"Empty transcription for {speaker} (silence or noise)")
                    print(f"Raw result: {result}")
                    print(f"No files saved (empty transcription)")
                    
            else:
                print(f"Transcription failed: {response.status_code}")
                print(f"Response text: {response.text}")

        except httpx.ReadError as e:
            # Network read error - connection was closed/interrupted
            logger.error(f"Network read error transcribing audio for {speaker} in {conference_id} (ID: {timestamp}): {e}")
            print(f"Network error transcribing audio: {e}")
            
            # Send cancellation message to remove loading bubble from UI
            try:
                await self.notification_manager.send_transcription_cancelled("agent_channel", speaker, conference_id, timestamp)
                logger.info(f"Sent transcription_cancelled for {speaker} (ID: {timestamp}) due to network error")
            except Exception as cancel_error:
                logger.error(f"Failed to send transcription_cancelled message: {cancel_error}")
        
        except httpx.RequestError as e:
            # Other HTTP request errors (timeout, connection error, etc.)
            logger.error(f"HTTP request error transcribing audio for {speaker} in {conference_id} (ID: {timestamp}): {e}")
            print(f"HTTP error transcribing audio: {e}")
            
            # Send cancellation message to remove loading bubble from UI
            try:
                await self.notification_manager.send_transcription_cancelled("agent_channel", speaker, conference_id, timestamp)
                logger.info(f"Sent transcription_cancelled for {speaker} (ID: {timestamp}) due to HTTP error")
            except Exception as cancel_error:
                logger.error(f"Failed to send transcription_cancelled message: {cancel_error}")
        
        except Exception as e:
            # Any other unexpected error
            logger.error(f"Error transcribing audio for {speaker} in {conference_id} (ID: {timestamp}): {type(e).__name__}: {e}", exc_info=True)
            print(f"Error transcribing audio: {type(e).__name__}: {e}")
            traceback.print_exc()
            
            # Send cancellation message to remove loading bubble from UI
            try:
                await self.notification_manager.send_transcription_cancelled("agent_channel", speaker, conference_id, timestamp)
                logger.info(f"Sent transcription_cancelled for {speaker} (ID: {timestamp}) due to error")
            except Exception as cancel_error:
                logger.error(f"Failed to send transcription_cancelled message: {cancel_error}")
    
    def cleanup_queue(self, conference_id: str):
        if conference_id in self.transcription_queues:
            asyncio.create_task(self.transcription_queues[conference_id].put((None, None, None)))
            
            if conference_id in self.transcription_processors:
                processor_task = self.transcription_processors[conference_id]
                if not processor_task.done():
                    processor_task.cancel()
                if conference_id in self.transcription_processors:
                    del self.transcription_processors[conference_id]
            
            if conference_id in self.transcription_queues:
                del self.transcription_queues[conference_id]

