"""
Chunk-Based STT Evaluation: Simulating Production Streaming Behavior

This evaluation splits audio files into small chunks (2-3 seconds) and sends
each chunk separately to STT APIs, simulating real-time streaming behavior
in production where audio arrives incrementally.

Key Metrics:
- Number of API calls per conversation
- Per-chunk latency (should be <2s for real-time)
- Total cost (chunks × cost per chunk)
- Quality: Does chunked transcription maintain accuracy?
"""
import json
import sys
import asyncio
import time
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime

# Add parent directories to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from app.services.stt_service import OpenAISTTService, GroqSTTService
from evaluation.utils.audio_chunker import AudioChunker


class ChunkedSTTEvaluator:
    """Evaluator for chunk-based STT to simulate streaming"""

    def __init__(self, chunk_duration_ms: int = 2000):
        """
        Initialize evaluator

        Args:
            chunk_duration_ms: Duration of each audio chunk in milliseconds (default: 2s)
        """
        self.openai_service = None
        self.groq_service = None
        self.chunk_duration_ms = chunk_duration_ms
        self.chunker = AudioChunker(chunk_duration_ms)

        # Pricing per second of audio
        self.pricing = {
            'openai': 0.006 / 60,  # $0.006 per minute
            'groq': 0.111 / 3600   # $0.111 per hour
        }

        # Statistics tracking
        self.stats = {
            'openai': {
                'total_cost': 0.0,
                'total_latency': 0.0,
                'total_chunks': 0,
                'total_audio_duration': 0.0,
                'errors': 0,
                'latencies': []  # Track individual chunk latencies
            },
            'groq': {
                'total_cost': 0.0,
                'total_latency': 0.0,
                'total_chunks': 0,
                'total_audio_duration': 0.0,
                'errors': 0,
                'latencies': []
            }
        }

    def initialize_services(self):
        """Initialize STT services"""
        print("\n" + "="*60)
        print("INITIALIZING STT SERVICES")
        print("="*60)

        try:
            self.openai_service = OpenAISTTService()
            print("✓ OpenAI Whisper service initialized")
        except Exception as e:
            print(f"✗ OpenAI service failed: {e}")

        try:
            self.groq_service = GroqSTTService()
            print("✓ Groq Whisper service initialized")
        except Exception as e:
            print(f"✗ Groq service failed: {e}")

        if not self.openai_service and not self.groq_service:
            raise RuntimeError("No STT services could be initialized")

    async def transcribe_chunk(
        self,
        provider: str,
        chunk_audio: bytes,
        chunk_num: int,
        chunk_duration_ms: int,
        channel: str
    ) -> Dict[str, Any]:
        """
        Transcribe a single audio chunk

        Args:
            provider: "openai" or "groq"
            chunk_audio: Audio bytes for this chunk
            chunk_num: Chunk number (1-indexed)
            chunk_duration_ms: Duration of chunk in milliseconds
            channel: "customer" or "agent"

        Returns:
            Dictionary with transcription results
        """
        try:
            service = self.openai_service if provider == 'openai' else self.groq_service

            # Measure latency
            start_time = time.time()
            response = await service.transcribe_audio(chunk_audio, channel=channel, language="en")
            latency_ms = (time.time() - start_time) * 1000

            # Calculate cost based on chunk duration
            duration_seconds = chunk_duration_ms / 1000
            cost = duration_seconds * self.pricing[provider]

            # Update stats
            self.stats[provider]['total_cost'] += cost
            self.stats[provider]['total_latency'] += latency_ms
            self.stats[provider]['total_chunks'] += 1
            self.stats[provider]['total_audio_duration'] += duration_seconds
            self.stats[provider]['latencies'].append(latency_ms)

            return {
                'chunk_num': chunk_num,
                'text': response.text,
                'duration_ms': chunk_duration_ms,
                'latency_ms': latency_ms,
                'cost': cost,
                'error': None
            }

        except Exception as e:
            self.stats[provider]['errors'] += 1
            return {
                'chunk_num': chunk_num,
                'text': None,
                'duration_ms': chunk_duration_ms,
                'latency_ms': 0,
                'cost': 0,
                'error': str(e)
            }

    async def evaluate_audio_file(
        self,
        audio_path: Path,
        file_name: str,
        channel: str
    ) -> Dict[str, Any]:
        """
        Evaluate a single audio file by chunking and transcribing

        Args:
            audio_path: Path to audio file
            file_name: Name of file (e.g., "user.mp3")
            channel: "customer" or "agent"

        Returns:
            Dictionary with chunked transcription results
        """
        file_size_mb = audio_path.stat().st_size / (1024 * 1024)

        print(f"\n  [{file_name}] Size: {file_size_mb:.2f}MB")

        # Skip large files (API limit)
        if file_size_mb > 25:
            print(f"    ⚠️  File too large ({file_size_mb:.2f}MB > 25MB), skipping...")
            return {
                'openai': {'error': 'File too large', 'chunks': [], 'full_text': None},
                'groq': {'error': 'File too large', 'chunks': [], 'full_text': None}
            }

        # Chunk the audio
        print(f"    Chunking audio ({self.chunk_duration_ms}ms chunks)...")
        chunks = self.chunker.chunk_audio_file(audio_path)
        print(f"    Created {len(chunks)} chunks")

        # Transcribe each chunk with both providers
        results = {'openai': {'chunks': [], 'full_text': ''}, 'groq': {'chunks': [], 'full_text': ''}}

        for chunk_audio, chunk_num, chunk_duration in chunks:
            print(f"    Chunk {chunk_num}/{len(chunks)} ({chunk_duration}ms):")

            for provider in ['openai', 'groq']:
                result = await self.transcribe_chunk(
                    provider, chunk_audio, chunk_num, chunk_duration, channel
                )
                results[provider]['chunks'].append(result)

                if result['error']:
                    print(f"      [{provider.upper()}] ✗ Error: {result['error'][:40]}")
                else:
                    # Append to full text
                    if result['text']:
                        results[provider]['full_text'] += ' ' + result['text'].strip()

                    print(f"      [{provider.upper()}] ✓ Latency: {result['latency_ms']:.0f}ms, "
                          f"Cost: ${result['cost']:.6f}")

        return results

    async def evaluate_conversation(
        self,
        conversation_dir: Path,
        conv_index: int,
        total_convs: int
    ) -> Dict[str, Any]:
        """
        Evaluate one conversation using chunked approach

        Args:
            conversation_dir: Path to conversation directory
            conv_index: Current conversation index
            total_convs: Total number of conversations

        Returns:
            Dictionary with conversation results
        """
        conv_id = conversation_dir.name

        print(f"\n{'#'*60}")
        print(f"CONVERSATION {conv_index}/{total_convs}: {conv_id}")
        print(f"{'#'*60}")

        results = {
            'conversation_id': conv_id,
            'chunk_duration_ms': self.chunk_duration_ms,
            'files': {}
        }

        # Process both user and assistant audio
        for audio_file in ['user.mp3', 'assistant.mp3']:
            audio_path = conversation_dir / audio_file

            if not audio_path.exists():
                print(f"  ⚠️  {audio_file} not found, skipping...")
                continue

            channel = 'customer' if 'user' in audio_file else 'agent'
            file_results = await self.evaluate_audio_file(audio_path, audio_file, channel)
            results['files'][audio_file] = file_results

        # Print progress summary
        print(f"\n{'─'*60}")
        print(f"PROGRESS: {conv_index}/{total_convs} conversations completed")
        print(f"{'─'*60}")

        for provider in ['openai', 'groq']:
            stats = self.stats[provider]
            avg_latency = stats['total_latency'] / stats['total_chunks'] if stats['total_chunks'] > 0 else 0
            print(f"{provider.upper()}:")
            print(f"  Total chunks: {stats['total_chunks']}")
            print(f"  Total cost: ${stats['total_cost']:.4f}")
            print(f"  Avg latency: {avg_latency:.0f}ms")
            print(f"  Errors: {stats['errors']}")

        return results

    async def run_evaluation(
        self,
        voice_samples_dir: Path,
        max_conversations: int = None
    ) -> Dict[str, Any]:
        """
        Run full chunked STT evaluation

        Args:
            voice_samples_dir: Directory containing conversation subdirectories
            max_conversations: Maximum number of conversations to evaluate (None = all)

        Returns:
            Dictionary with evaluation results
        """
        print(f"\n{'='*60}")
        print("CHUNK-BASED STT EVALUATION")
        print(f"{'='*60}")
        print(f"Voice samples: {voice_samples_dir}")
        print(f"Chunk duration: {self.chunk_duration_ms}ms ({self.chunk_duration_ms/1000}s)")
        print(f"{'='*60}\n")

        # Get conversation directories
        conversation_dirs = sorted([d for d in voice_samples_dir.iterdir() if d.is_dir()])

        if max_conversations:
            conversation_dirs = conversation_dirs[:max_conversations]

        print(f"Evaluating {len(conversation_dirs)} conversations\n")

        # Evaluate each conversation
        conversation_results = []
        for i, conv_dir in enumerate(conversation_dirs, 1):
            result = await self.evaluate_conversation(conv_dir, i, len(conversation_dirs))
            conversation_results.append(result)

        print(f"\n{'='*60}")
        print("EVALUATION COMPLETE")
        print(f"{'='*60}\n")

        # Compile results
        results = {
            'metadata': {
                'timestamp': datetime.now().isoformat(),
                'num_conversations': len(conversation_dirs),
                'chunk_duration_ms': self.chunk_duration_ms,
                'voice_samples_dir': str(voice_samples_dir)
            },
            'conversations': conversation_results,
            'summary': self._calculate_summary()
        }

        return results

    def _calculate_summary(self) -> Dict[str, Any]:
        """Calculate summary statistics"""
        summary = {}

        for provider in ['openai', 'groq']:
            stats = self.stats[provider]
            count = stats['total_chunks']
            latencies = stats['latencies']

            # Calculate latency percentiles
            if latencies:
                sorted_latencies = sorted(latencies)
                p50 = sorted_latencies[len(sorted_latencies) // 2]
                p95 = sorted_latencies[int(len(sorted_latencies) * 0.95)]
                p99 = sorted_latencies[int(len(sorted_latencies) * 0.99)] if len(sorted_latencies) > 100 else p95
                max_latency = max(latencies)
            else:
                p50 = p95 = p99 = max_latency = 0

            summary[provider] = {
                'total_chunks_processed': count,
                'total_errors': stats['errors'],
                'success_rate': (count - stats['errors']) / count if count > 0 else 0,
                'total_cost': stats['total_cost'],
                'total_audio_duration_s': stats['total_audio_duration'],
                'total_latency_ms': stats['total_latency'],
                'avg_latency_ms': stats['total_latency'] / count if count > 0 else 0,
                'p50_latency_ms': p50,
                'p95_latency_ms': p95,
                'p99_latency_ms': p99,
                'max_latency_ms': max_latency,
                'avg_cost_per_chunk': stats['total_cost'] / count if count > 0 else 0,
                'chunks_under_2s': sum(1 for lat in latencies if lat < 2000) if latencies else 0,
                'chunks_under_2s_pct': (sum(1 for lat in latencies if lat < 2000) / len(latencies) * 100) if latencies else 0
            }

        return summary

    def save_results(self, results: Dict[str, Any], output_path: Path):
        """Save evaluation results"""
        with open(output_path, 'w') as f:
            json.dump(results, f, indent=2)

        print(f"\n{'='*60}")
        print(f"Results saved to: {output_path}")
        print(f"{'='*60}\n")


async def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(description='Run chunk-based STT evaluation')
    parser.add_argument('--chunk-duration', type=int, default=2000,
                        help='Chunk duration in milliseconds (default: 2000ms)')
    parser.add_argument('--max-conversations', type=int, default=None,
                        help='Maximum number of conversations to evaluate (default: all)')
    parser.add_argument('--output-suffix', type=str, default='',
                        help='Suffix for output filename (default: none)')

    args = parser.parse_args()

    # Path to voice samples
    voice_samples_dir = Path(__file__).parent.parent.parent / 'tests' / 'ThoughtWorks Financial Hardship Voice Samples'

    if not voice_samples_dir.exists():
        print(f"❌ Voice samples directory not found: {voice_samples_dir}")
        sys.exit(1)

    try:
        evaluator = ChunkedSTTEvaluator(chunk_duration_ms=args.chunk_duration)
        evaluator.initialize_services()

        results = await evaluator.run_evaluation(
            voice_samples_dir,
            max_conversations=args.max_conversations
        )

        # Save results
        output_dir = Path(__file__).parent.parent / 'results'
        output_dir.mkdir(exist_ok=True)

        output_filename = f'stt_chunked_evaluation{args.output_suffix}_results.json'
        output_file = output_dir / output_filename

        evaluator.save_results(results, output_file)

        # Print summary
        print("="*60)
        print("SUMMARY STATISTICS")
        print("="*60)

        for provider in ['openai', 'groq']:
            summary = results['summary'][provider]
            print(f"\n{provider.upper()}:")
            print(f"  Total Chunks: {summary['total_chunks_processed']}")
            print(f"  Success Rate: {summary['success_rate']*100:.1f}%")
            print(f"  Total Cost: ${summary['total_cost']:.4f}")
            print(f"  Total Audio: {summary['total_audio_duration_s']:.1f}s")
            print(f"  Avg Latency: {summary['avg_latency_ms']:.0f}ms")
            print(f"  P50 Latency: {summary['p50_latency_ms']:.0f}ms")
            print(f"  P95 Latency: {summary['p95_latency_ms']:.0f}ms")
            print(f"  P99 Latency: {summary['p99_latency_ms']:.0f}ms")
            print(f"  Max Latency: {summary['max_latency_ms']:.0f}ms")
            print(f"  Chunks <2s: {summary['chunks_under_2s']}/{summary['total_chunks_processed']} "
                  f"({summary['chunks_under_2s_pct']:.1f}%)")
            print(f"  Avg Cost/Chunk: ${summary['avg_cost_per_chunk']:.6f}")

        # Comparison
        print(f"\n{'='*60}")
        print("COMPARISON")
        print(f"{'='*60}")
        groq_summary = results['summary']['groq']
        openai_summary = results['summary']['openai']

        cost_ratio = openai_summary['total_cost'] / groq_summary['total_cost'] if groq_summary['total_cost'] > 0 else 0
        latency_ratio = openai_summary['avg_latency_ms'] / groq_summary['avg_latency_ms'] if groq_summary['avg_latency_ms'] > 0 else 0

        print(f"Groq vs OpenAI:")
        print(f"  Cost: ${groq_summary['total_cost']:.4f} vs ${openai_summary['total_cost']:.4f}")
        print(f"  Groq is {cost_ratio:.1f}x cheaper")
        print(f"  Latency: {groq_summary['avg_latency_ms']:.0f}ms vs {openai_summary['avg_latency_ms']:.0f}ms")
        print(f"  Groq is {latency_ratio:.1f}x faster")

    except Exception as e:
        print(f"\n❌ Evaluation failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
