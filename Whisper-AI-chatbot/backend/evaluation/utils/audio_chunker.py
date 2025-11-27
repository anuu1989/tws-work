"""
Audio Chunking Utility for STT Evaluation

Splits audio files into smaller chunks to simulate real-time streaming behavior.
This helps evaluate STT performance in production-like scenarios where audio
arrives in small increments rather than complete files.
"""
import io
from pathlib import Path
from typing import List, Tuple
from pydub import AudioSegment


class AudioChunker:
    """Splits audio files into chunks for streaming-like evaluation"""

    def __init__(self, chunk_duration_ms: int = 2000):
        """
        Initialize audio chunker

        Args:
            chunk_duration_ms: Duration of each chunk in milliseconds (default: 2000ms = 2s)
        """
        self.chunk_duration_ms = chunk_duration_ms

    def chunk_audio_file(self, audio_path: Path) -> List[Tuple[bytes, int, int]]:
        """
        Split audio file into chunks

        Args:
            audio_path: Path to audio file (mp3, wav, etc.)

        Returns:
            List of tuples: (chunk_audio_bytes, chunk_number, chunk_duration_ms)
        """
        # Load audio file
        audio = AudioSegment.from_file(str(audio_path))

        # Calculate number of chunks
        total_duration_ms = len(audio)
        num_chunks = (total_duration_ms + self.chunk_duration_ms - 1) // self.chunk_duration_ms

        chunks = []
        for i in range(num_chunks):
            # Calculate chunk boundaries
            start_ms = i * self.chunk_duration_ms
            end_ms = min(start_ms + self.chunk_duration_ms, total_duration_ms)

            # Extract chunk
            chunk = audio[start_ms:end_ms]

            # Convert to bytes (mp3 format for API compatibility)
            buffer = io.BytesIO()
            chunk.export(buffer, format="mp3")
            chunk_bytes = buffer.getvalue()

            # Calculate actual chunk duration
            chunk_duration = end_ms - start_ms

            chunks.append((chunk_bytes, i + 1, chunk_duration))

        return chunks

    def get_chunk_info(self, audio_path: Path) -> dict:
        """
        Get information about how audio will be chunked without actually chunking

        Args:
            audio_path: Path to audio file

        Returns:
            Dictionary with chunk information
        """
        audio = AudioSegment.from_file(str(audio_path))
        total_duration_ms = len(audio)
        num_chunks = (total_duration_ms + self.chunk_duration_ms - 1) // self.chunk_duration_ms

        return {
            'total_duration_ms': total_duration_ms,
            'total_duration_s': total_duration_ms / 1000,
            'chunk_duration_ms': self.chunk_duration_ms,
            'num_chunks': num_chunks,
            'file_size_mb': audio_path.stat().st_size / (1024 * 1024)
        }


def estimate_production_calls(audio_path: Path, chunk_duration_ms: int = 2000) -> dict:
    """
    Estimate number of API calls and costs for production streaming

    Args:
        audio_path: Path to audio file
        chunk_duration_ms: Chunk duration in milliseconds

    Returns:
        Dictionary with estimates
    """
    chunker = AudioChunker(chunk_duration_ms)
    info = chunker.get_chunk_info(audio_path)

    # STT pricing (per second of audio)
    pricing = {
        'openai': 0.006 / 60,  # $0.006 per minute
        'groq': 0.111 / 3600   # $0.111 per hour
    }

    duration_seconds = info['total_duration_s']

    return {
        'audio_duration_s': duration_seconds,
        'num_chunks': info['num_chunks'],
        'estimated_cost_openai': duration_seconds * pricing['openai'],
        'estimated_cost_groq': duration_seconds * pricing['groq'],
        'chunk_size_s': chunk_duration_ms / 1000
    }
