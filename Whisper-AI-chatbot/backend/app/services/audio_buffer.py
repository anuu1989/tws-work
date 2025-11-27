import logging
import time
from typing import List, Optional

logger = logging.getLogger(__name__)


class AudioBuffer:
    SAMPLE_RATE = 8000
    MAX_BUFFER_DURATION = 13.0
    MIN_AUDIO_DURATION = 1.0

    SILENCE_THRESHOLD = 200
    SILENCE_DURATION_LIMIT = 1.5
    MAX_SILENCE_TO_KEEP = 0.5
    OVERLAP_DURATION = 0.2

    def __init__(self, conference_id: str, speaker: str):
        self.conference_id = conference_id
        self.speaker = speaker

        self.audio_chunks: List[bytes] = []
        self.silence_chunks: List[bytes] = []
        self.overlap_chunks: List[bytes] = []

        self.first_speech_detected = False
        self.last_transcribe_time: Optional[float] = None
        self.last_speech_time: Optional[float] = None
        self.is_processing = False
        self.silence_triggered = False  # Prevent duplicate silence-based transcriptions

        self.sample_rate = self.SAMPLE_RATE
        self.max_buffer_duration = self.MAX_BUFFER_DURATION
        self.min_audio_duration = self.MIN_AUDIO_DURATION
        self.silence_threshold = self.SILENCE_THRESHOLD
        self.silence_duration_limit = self.SILENCE_DURATION_LIMIT
        self.overlap_duration = self.OVERLAP_DURATION

    def on_speech_start(self):
        if not self.first_speech_detected:
            self.first_speech_detected = True
            self.last_transcribe_time = time.time()
            self.last_speech_time = time.time()
            logger.info(f"First speech detected for {self.speaker}, starting VAD buffering")

    def add_chunk(self, audio_data: bytes, is_speech: bool = True):
        if not self.first_speech_detected and is_speech:
            self.first_speech_detected = True
            self.last_transcribe_time = time.time()
            self.last_speech_time = time.time()
            logger.info(f"Auto-initialized VAD buffer for {self.speaker} on first speech")
        
        if not self.first_speech_detected:
            return
        
        if is_speech:
            if self.silence_chunks:
                max_silence_to_keep = 0.5  # seconds
                max_silence_bytes = int(max_silence_to_keep * self.sample_rate)

                total_silence_bytes = sum(len(chunk) for chunk in self.silence_chunks)

                if total_silence_bytes > max_silence_bytes:
                    silence_to_add = []
                    silence_bytes = 0

                    for chunk in reversed(self.silence_chunks):
                        silence_bytes += len(chunk)
                        silence_to_add.insert(0, chunk)
                        if silence_bytes >= max_silence_bytes:
                            break

                    self.audio_chunks.extend(silence_to_add)
                    logger.debug(f"Added {silence_bytes / self.sample_rate:.2f}s silence (trimmed from {total_silence_bytes / self.sample_rate:.2f}s)")
                else:
                    self.audio_chunks.extend(self.silence_chunks)

                self.silence_chunks = []

            self.audio_chunks.append(audio_data)
            self.last_speech_time = time.time()
            self.silence_triggered = False
        else:
            self.silence_chunks.append(audio_data)

            total_silence_bytes = sum(len(chunk) for chunk in self.silence_chunks)
            silence_duration = total_silence_bytes / self.sample_rate

            if silence_duration > self.silence_duration_limit:
                while total_silence_bytes / self.sample_rate > self.silence_duration_limit and self.silence_chunks:
                    removed_chunk = self.silence_chunks.pop(0)
                    total_silence_bytes -= len(removed_chunk)

    def should_transcribe_on_silence(self) -> bool:
        if not self.first_speech_detected or self.is_processing or self.silence_triggered:
            return False
        
        if not self.last_speech_time:
            return False
        
        total_bytes = sum(len(chunk) for chunk in self.audio_chunks)
        audio_duration = total_bytes / self.sample_rate
        
        if audio_duration < self.min_audio_duration:
            return False
        
        total_silence_bytes = sum(len(chunk) for chunk in self.silence_chunks)
        silence_duration = total_silence_bytes / self.sample_rate

        if silence_duration >= self.silence_duration_limit:
            logger.info(f"Silence-based transcription for {self.speaker} ({audio_duration:.1f}s audio, {silence_duration:.2f}s silence)")
            self.silence_triggered = True
            return True
        
        return False

    def should_transcribe(self, force: bool = False) -> bool:
        if not self.first_speech_detected or self.is_processing:
            return False

        total_bytes = sum(len(chunk) for chunk in self.audio_chunks)
        audio_duration = total_bytes / self.sample_rate

        if audio_duration < self.min_audio_duration:
            return False

        if force:
            logger.info(f"Force transcription for {self.speaker} (speaker changed, {audio_duration:.1f}s buffered)")
            return True

        if audio_duration >= self.max_buffer_duration:
            logger.info(f"Max buffer duration ({self.max_buffer_duration}s of audio) reached for {self.speaker}")
            return True

        return False

    def get_audio_data(self, include_overlap: bool = False) -> bytes:
        if not include_overlap and self.overlap_chunks:
            overlap_size = sum(len(chunk) for chunk in self.overlap_chunks)

            all_audio = b''.join(self.audio_chunks)

            if len(all_audio) > overlap_size:
                return all_audio[overlap_size:]
            else:
                return all_audio
        else:
            return b''.join(self.audio_chunks)

    def reset(self):
        overlap_size_bytes = int(self.overlap_duration * self.sample_rate)

        total_bytes = sum(len(chunk) for chunk in self.audio_chunks)

        if total_bytes > overlap_size_bytes:
            overlap_bytes = 0
            self.overlap_chunks = []

            for chunk in reversed(self.audio_chunks):
                overlap_bytes += len(chunk)
                self.overlap_chunks.insert(0, chunk)
                if overlap_bytes >= overlap_size_bytes:
                    break

            logger.debug(f"Keeping {overlap_bytes / self.sample_rate:.2f}s overlap for {self.speaker} (will be excluded from transcription)")
        else:
            self.overlap_chunks = []

        self.audio_chunks = self.overlap_chunks.copy()
        self.silence_chunks = []
        self.last_transcribe_time = time.time()
        self.last_speech_time = None
        self.silence_triggered = False
        self.is_processing = False

