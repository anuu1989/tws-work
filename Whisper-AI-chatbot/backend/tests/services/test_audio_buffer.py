"""
Unit tests for AudioBuffer service.
"""

import time
from unittest.mock import Mock, patch
from app.services.audio_buffer import AudioBuffer


def test_audio_buffer_initialization():
    """Test AudioBuffer initialization"""
    buffer = AudioBuffer("conference_123", "customer")
    
    assert buffer.conference_id == "conference_123"
    assert buffer.speaker == "customer"
    assert buffer.audio_chunks == []
    assert buffer.silence_chunks == []
    assert buffer.overlap_chunks == []
    assert buffer.first_speech_detected == False
    assert buffer.last_transcribe_time is None
    assert buffer.last_speech_time is None
    assert buffer.is_processing == False
    assert buffer.silence_triggered == False


def test_on_speech_start():
    """Test on_speech_start method"""
    buffer = AudioBuffer("conference_123", "customer")
    
    assert buffer.first_speech_detected == False
    assert buffer.last_transcribe_time is None
    
    buffer.on_speech_start()
    
    assert buffer.first_speech_detected == True
    assert buffer.last_transcribe_time is not None
    assert buffer.last_speech_time is not None


def test_add_chunk_speech_auto_initialize():
    """Test add_chunk auto-initializes on first speech"""
    buffer = AudioBuffer("conference_123", "customer")
    
    assert buffer.first_speech_detected == False
    
    buffer.add_chunk(b"audio_data", is_speech=True)
    
    assert buffer.first_speech_detected == True
    assert len(buffer.audio_chunks) == 1
    assert buffer.audio_chunks[0] == b"audio_data"


def test_add_chunk_silence_before_speech():
    """Test add_chunk ignores silence before speech detected"""
    buffer = AudioBuffer("conference_123", "customer")
    
    buffer.add_chunk(b"silence_data", is_speech=False)
    
    assert buffer.first_speech_detected == False
    assert len(buffer.audio_chunks) == 0
    assert len(buffer.silence_chunks) == 0


def test_add_chunk_speech_after_initialization():
    """Test add_chunk adds speech chunks after initialization"""
    buffer = AudioBuffer("conference_123", "customer")
    buffer.on_speech_start()
    
    buffer.add_chunk(b"speech1", is_speech=True)
    buffer.add_chunk(b"speech2", is_speech=True)
    
    assert len(buffer.audio_chunks) == 2
    assert buffer.audio_chunks[0] == b"speech1"
    assert buffer.audio_chunks[1] == b"speech2"


def test_add_chunk_silence_after_speech():
    """Test add_chunk handles silence after speech"""
    buffer = AudioBuffer("conference_123", "customer")
    buffer.on_speech_start()
    
    buffer.add_chunk(b"speech", is_speech=True)
    buffer.add_chunk(b"silence1", is_speech=False)
    buffer.add_chunk(b"silence2", is_speech=False)
    
    assert len(buffer.audio_chunks) == 1
    assert len(buffer.silence_chunks) == 2


def test_should_transcribe_not_initialized():
    """Test should_transcribe returns False when not initialized"""
    buffer = AudioBuffer("conference_123", "customer")
    
    assert buffer.should_transcribe() == False
    assert buffer.should_transcribe(force=True) == False


def test_should_transcribe_processing():
    """Test should_transcribe returns False when processing"""
    buffer = AudioBuffer("conference_123", "customer")
    buffer.on_speech_start()
    buffer.is_processing = True
    
    assert buffer.should_transcribe() == False


def test_should_transcribe_min_duration():
    """Test should_transcribe returns False if audio too short"""
    buffer = AudioBuffer("conference_123", "customer")
    buffer.on_speech_start()
    
    # Add small amount of audio (less than MIN_AUDIO_DURATION)
    small_audio = b"x" * (int(buffer.sample_rate * 0.5))  # 0.5 seconds
    buffer.add_chunk(small_audio, is_speech=True)
    
    assert buffer.should_transcribe() == False


def test_should_transcribe_force():
    """Test should_transcribe with force=True"""
    buffer = AudioBuffer("conference_123", "customer")
    buffer.on_speech_start()
    
    # Add minimum audio
    audio = b"x" * (int(buffer.sample_rate * 1.5))  # 1.5 seconds
    buffer.add_chunk(audio, is_speech=True)
    
    assert buffer.should_transcribe(force=True) == True


def test_should_transcribe_max_duration():
    """Test should_transcribe returns True when max duration reached"""
    buffer = AudioBuffer("conference_123", "customer")
    buffer.on_speech_start()
    
    # Add audio exceeding max buffer duration
    audio = b"x" * (int(buffer.sample_rate * buffer.MAX_BUFFER_DURATION * 1.1))
    buffer.add_chunk(audio, is_speech=True)
    
    assert buffer.should_transcribe() == True


def test_should_transcribe_on_silence_not_initialized():
    """Test should_transcribe_on_silence returns False when not initialized"""
    buffer = AudioBuffer("conference_123", "customer")
    
    assert buffer.should_transcribe_on_silence() == False


def test_should_transcribe_on_silence_processing():
    """Test should_transcribe_on_silence returns False when processing"""
    buffer = AudioBuffer("conference_123", "customer")
    buffer.on_speech_start()
    buffer.is_processing = True
    
    assert buffer.should_transcribe_on_silence() == False


def test_should_transcribe_on_silence_insufficient_audio():
    """Test should_transcribe_on_silence returns False with insufficient audio"""
    buffer = AudioBuffer("conference_123", "customer")
    buffer.on_speech_start()
    
    # Add small amount of audio
    small_audio = b"x" * (int(buffer.sample_rate * 0.5))
    buffer.add_chunk(small_audio, is_speech=True)
    
    # Add silence
    silence = b"x" * (int(buffer.sample_rate * 2.0))
    buffer.add_chunk(silence, is_speech=False)
    
    assert buffer.should_transcribe_on_silence() == False


def test_should_transcribe_on_silence_sufficient_silence():
    """Test should_transcribe_on_silence returns True with sufficient silence"""
    buffer = AudioBuffer("conference_123", "customer")
    buffer.on_speech_start()
    
    # Add sufficient audio (need at least MIN_AUDIO_DURATION)
    audio = b"x" * (int(buffer.sample_rate * buffer.MIN_AUDIO_DURATION * 1.1))
    buffer.add_chunk(audio, is_speech=True)
    
    # Add silence in chunks - need to add enough to exceed SILENCE_DURATION_LIMIT
    # But note: add_chunk will trim silence if it exceeds limit, so we need to add
    # silence that's exactly at or just above the limit
    silence_chunk_size = int(buffer.sample_rate * buffer.SILENCE_DURATION_LIMIT)
    # Add silence in smaller chunks to avoid immediate trimming
    for _ in range(2):
        buffer.add_chunk(b"x" * (silence_chunk_size // 2), is_speech=False)
    
    # Now check - silence should be at or above limit
    assert buffer.should_transcribe_on_silence() == True
    assert buffer.silence_triggered == True


def test_get_audio_data_without_overlap():
    """Test get_audio_data without overlap"""
    buffer = AudioBuffer("conference_123", "customer")
    buffer.audio_chunks = [b"chunk1", b"chunk2", b"chunk3"]
    
    result = buffer.get_audio_data(include_overlap=False)
    
    assert result == b"chunk1chunk2chunk3"


def test_get_audio_data_with_overlap():
    """Test get_audio_data with overlap exclusion"""
    buffer = AudioBuffer("conference_123", "customer")
    buffer.audio_chunks = [b"chunk1", b"chunk2", b"chunk3"]
    buffer.overlap_chunks = [b"chunk3"]
    
    result = buffer.get_audio_data(include_overlap=False)
    
    # Should exclude overlap - overlap_size is calculated from overlap_chunks
    # Since overlap_chunks is [b"chunk3"], it will try to exclude that from the end
    all_audio = b"chunk1chunk2chunk3"
    overlap_size = len(b"chunk3")
    expected = all_audio[overlap_size:] if len(all_audio) > overlap_size else all_audio
    assert result == expected


def test_reset():
    """Test reset method"""
    buffer = AudioBuffer("conference_123", "customer")
    buffer.on_speech_start()
    
    # Add enough audio to create overlap
    audio_size = int(buffer.sample_rate * buffer.overlap_duration * 2)
    buffer.audio_chunks = [b"x" * audio_size]
    buffer.silence_chunks = [b"silence"]
    buffer.is_processing = True
    buffer.silence_triggered = True
    
    buffer.reset()
    
    # After reset, audio_chunks should be set to overlap_chunks (which may be empty if audio is too short)
    assert len(buffer.silence_chunks) == 0
    assert buffer.is_processing == False
    assert buffer.silence_triggered == False
    assert buffer.last_transcribe_time is not None
    assert buffer.last_speech_time is None


def test_reset_with_overlap():
    """Test reset preserves overlap correctly"""
    buffer = AudioBuffer("conference_123", "customer")
    buffer.on_speech_start()
    
    # Add enough audio to create overlap
    audio_size = int(buffer.sample_rate * buffer.overlap_duration * 2)
    buffer.audio_chunks = [b"x" * audio_size]
    
    buffer.reset()
    
    assert len(buffer.overlap_chunks) > 0
    assert len(buffer.audio_chunks) == len(buffer.overlap_chunks)

