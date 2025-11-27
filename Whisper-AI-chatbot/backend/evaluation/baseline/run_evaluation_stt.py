"""
STT Evaluation: Groq Whisper vs OpenAI Whisper
Evaluates speech-to-text transcription across 10 voice samples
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


class STTEvaluator:
    """Evaluator for Speech-to-Text services"""

    def __init__(self):
        self.openai_service = None
        self.groq_service = None
        self.pricing = {
            'openai': 0.006 / 60,  # $0.006 per minute = $0.0001 per second
            'groq': 0.111 / 3600     # $0.111 per hour = per 3600 seconds
        }
        self.stats = {
            'openai': {'total_cost': 0.0, 'total_latency': 0.0, 'total_duration': 0.0, 'count': 0, 'errors': 0},
            'groq': {'total_cost': 0.0, 'total_latency': 0.0, 'total_duration': 0.0, 'count': 0, 'errors': 0}
        }

    def initialize_services(self):
        """Initialize STT services"""
        print("\nInitializing STT services...")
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

        print(f"✓ Initialized services\n")

    async def transcribe_audio_file(
        self,
        provider: str,
        audio_path: Path,
        channel: str
    ) -> Dict[str, Any]:
        """Transcribe a single audio file"""
        try:
            # Read audio file
            with open(audio_path, 'rb') as f:
                audio_data = f.read()

            # Select service
            service = self.openai_service if provider == 'openai' else self.groq_service

            # Transcribe with timing
            start_time = time.time()
            response = await service.transcribe_audio(audio_data, channel=channel, language="en")
            latency_ms = (time.time() - start_time) * 1000

            # Calculate cost based on duration
            duration_seconds = response.duration_seconds if response.duration_seconds else 0
            if provider == 'openai':
                cost = (duration_seconds / 60) * self.pricing['openai']
            else:  # groq
                cost = duration_seconds * self.pricing['groq']

            # Update stats
            self.stats[provider]['total_cost'] += cost
            self.stats[provider]['total_latency'] += latency_ms
            self.stats[provider]['total_duration'] += duration_seconds
            self.stats[provider]['count'] += 1

            return {
                'text': response.text,
                'duration': duration_seconds,
                'latency_ms': latency_ms,
                'cost': cost,
                'error': None
            }

        except Exception as e:
            print(f"  ✗ Error with {provider}: {str(e)}")
            self.stats[provider]['errors'] += 1
            return {
                'text': None,
                'duration': 0,
                'latency_ms': 0,
                'cost': 0,
                'error': str(e)
            }

    async def evaluate_conversation(
        self,
        conversation_dir: Path,
        conv_index: int,
        total_convs: int
    ) -> Dict[str, Any]:
        """Evaluate one conversation (user + assistant audio)"""

        conv_id = conversation_dir.name
        print(f"\n{'#'*60}")
        print(f"CONVERSATION {conv_index}/{total_convs}: {conv_id}")
        print(f"{'#'*60}\n")

        results = {
            'conversation_id': conv_id,
            'files': {}
        }

        # Process both user and assistant audio files
        for audio_file in ['user.mp3', 'assistant.mp3']:
            audio_path = conversation_dir / audio_file
            if not audio_path.exists():
                print(f"  ⚠️  {audio_file} not found, skipping...")
                continue

            channel = 'customer' if 'user' in audio_file else 'agent'
            file_size_mb = audio_path.stat().st_size / (1024 * 1024)

            print(f"[{audio_file}] Size: {file_size_mb:.2f}MB")

            # Skip files larger than 25MB (API limit)
            if file_size_mb > 25:
                print(f"  ⚠️  File too large ({file_size_mb:.2f}MB > 25MB limit), skipping...")
                results['files'][audio_file] = {
                    'openai': {'text': None, 'duration': 0, 'latency_ms': 0, 'cost': 0, 'error': 'File too large'},
                    'groq': {'text': None, 'duration': 0, 'latency_ms': 0, 'cost': 0, 'error': 'File too large'}
                }
                continue

            # Transcribe with both providers
            file_results = {}
            for provider in ['openai', 'groq']:
                print(f"  [{provider.upper()}] Transcribing...")
                result = await self.transcribe_audio_file(provider, audio_path, channel)

                if result['error']:
                    print(f"    ✗ Failed: {result['error'][:50]}")
                else:
                    print(f"    ✓ Duration: {result['duration']:.1f}s, "
                          f"Latency: {result['latency_ms']:.0f}ms, "
                          f"Cost: ${result['cost']:.6f}")
                    print(f"    Text preview: {result['text'][:80]}...")

                file_results[provider] = result

            results['files'][audio_file] = file_results

        # Print progress
        print(f"\n{'─'*60}")
        print(f"Progress: {conv_index}/{total_convs} conversations completed")
        for provider in ['openai', 'groq']:
            stats = self.stats[provider]
            avg_latency = stats['total_latency'] / stats['count'] if stats['count'] > 0 else 0
            print(f"  {provider.upper()}: Total cost=${stats['total_cost']:.4f}, "
                  f"Avg latency={avg_latency:.0f}ms, "
                  f"Errors={stats['errors']}")

        return results

    async def run_evaluation(self, voice_samples_dir: Path) -> Dict[str, Any]:
        """Run full STT evaluation"""

        print(f"\n{'='*60}")
        print("STARTING STT EVALUATION: GROQ VS OPENAI")
        print(f"{'='*60}")
        print(f"Voice samples directory: {voice_samples_dir}")
        print(f"{'='*60}\n")

        # Get all conversation directories
        conversation_dirs = sorted([d for d in voice_samples_dir.iterdir() if d.is_dir()])

        print(f"Found {len(conversation_dirs)} conversations\n")

        # Evaluate each conversation
        conversation_results = []
        for i, conv_dir in enumerate(conversation_dirs, 1):
            result = await self.evaluate_conversation(conv_dir, i, len(conversation_dirs))
            conversation_results.append(result)

        print(f"\n{'='*60}")
        print("EVALUATION COMPLETE")
        print(f"{'='*60}\n")

        # Compile final results
        results = {
            'metadata': {
                'timestamp': datetime.now().isoformat(),
                'num_conversations': len(conversation_dirs),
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
            count = stats['count']

            summary[provider] = {
                'total_files_processed': count,
                'total_errors': stats['errors'],
                'success_rate': (count - stats['errors']) / count if count > 0 else 0,
                'total_cost': stats['total_cost'],
                'total_audio_duration': stats['total_duration'],
                'total_latency': stats['total_latency'],
                'avg_latency_ms': stats['total_latency'] / count if count > 0 else 0,
                'avg_cost_per_file': stats['total_cost'] / count if count > 0 else 0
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

    # Path to voice samples
    voice_samples_dir = Path(__file__).parent.parent.parent / 'tests' / 'ThoughtWorks Financial Hardship Voice Samples'

    if not voice_samples_dir.exists():
        print(f"❌ Voice samples directory not found: {voice_samples_dir}")
        sys.exit(1)

    try:
        evaluator = STTEvaluator()
        evaluator.initialize_services()

        results = await evaluator.run_evaluation(voice_samples_dir)

        # Save results
        output_dir = Path(__file__).parent.parent / 'results'
        output_dir.mkdir(exist_ok=True)
        output_file = output_dir / 'stt_evaluation_results.json'

        evaluator.save_results(results, output_file)

        # Print summary
        print("SUMMARY STATISTICS")
        print("="*60)
        for provider in ['openai', 'groq']:
            summary = results['summary'][provider]
            print(f"\n{provider.upper()}:")
            print(f"  Files Processed: {summary['total_files_processed']}")
            print(f"  Success Rate: {summary['success_rate']*100:.1f}%")
            print(f"  Total Cost: ${summary['total_cost']:.4f}")
            print(f"  Total Audio Duration: {summary['total_audio_duration']:.1f}s")
            print(f"  Avg Latency: {summary['avg_latency_ms']:.0f}ms")
            print(f"  Avg Cost per File: ${summary['avg_cost_per_file']:.6f}")

    except Exception as e:
        print(f"\n❌ Evaluation failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
