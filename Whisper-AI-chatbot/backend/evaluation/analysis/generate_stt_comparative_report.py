"""
STT Comparative Analysis: Batch vs Chunk-Based Processing

Analyzes existing batch STT evaluation results and simulates chunk-based
processing to provide comparative insights on:
- Number of API calls
- Cost implications
- Latency patterns
- Real-time viability
"""
import json
import sys
from pathlib import Path
from typing import Dict, Any
from datetime import datetime


class STTComparativeAnalyzer:
    """Analyzes and compares batch vs chunk-based STT processing"""

    def __init__(self, batch_results_path: Path, chunk_duration_ms: int = 2000):
        """
        Initialize analyzer

        Args:
            batch_results_path: Path to batch STT evaluation results JSON
            chunk_duration_ms: Chunk duration in milliseconds (default: 2000ms)
        """
        self.batch_results_path = batch_results_path
        self.chunk_duration_ms = chunk_duration_ms

        with open(batch_results_path, 'r') as f:
            self.batch_data = json.load(f)

        # STT pricing per second
        self.pricing = {
            'openai': 0.006 / 60,  # $0.006 per minute
            'groq': 0.111 / 3600   # $0.111 per hour
        }

    def simulate_chunked_processing(self) -> Dict[str, Any]:
        """
        Simulate chunk-based processing based on batch results

        Returns:
            Dictionary with simulated chunk statistics
        """
        simulated_stats = {
            'openai': {
                'total_chunks': 0,
                'total_api_calls': 0,
                'estimated_per_chunk_latency_ms': 0,
                'estimated_total_sequential_time_s': 0,
                'total_cost': 0,
                'conversations': []
            },
            'groq': {
                'total_chunks': 0,
                'total_api_calls': 0,
                'estimated_per_chunk_latency_ms': 0,
                'estimated_total_sequential_time_s': 0,
                'total_cost': 0,
                'conversations': []
            }
        }

        chunk_duration_s = self.chunk_duration_ms / 1000

        for conv in self.batch_data['conversations']:
            conv_id = conv['conversation_id']

            for provider in ['openai', 'groq']:
                conv_stats = {
                    'conversation_id': conv_id,
                    'files': {}
                }

                total_conv_chunks = 0
                total_conv_duration = 0

                for file_name, file_results in conv['files'].items():
                    provider_result = file_results[provider]

                    if provider_result['error']:
                        # Skip files with errors
                        conv_stats['files'][file_name] = {
                            'error': provider_result['error'],
                            'num_chunks': 0
                        }
                        continue

                    # Calculate number of chunks
                    duration_s = provider_result['duration']
                    num_chunks = int(duration_s / chunk_duration_s) + (1 if duration_s % chunk_duration_s > 0 else 0)

                    # Estimate per-chunk latency based on batch latency
                    # Assumption: chunk latency is proportional to chunk size
                    # but with some overhead per API call
                    batch_latency_ms = provider_result['latency_ms']

                    # Estimate: base overhead + processing time
                    # Base overhead: ~500ms per API call (network, API queue, etc.)
                    # Processing time: proportional to audio duration
                    base_overhead_ms = 500
                    processing_time_per_second = (batch_latency_ms - base_overhead_ms) / duration_s if duration_s > 0 else 0
                    estimated_per_chunk_latency = base_overhead_ms + (processing_time_per_second * chunk_duration_s)

                    # Cost is same (charged per second of audio)
                    chunk_cost = provider_result['cost']

                    conv_stats['files'][file_name] = {
                        'duration_s': duration_s,
                        'num_chunks': num_chunks,
                        'batch_latency_ms': batch_latency_ms,
                        'estimated_per_chunk_latency_ms': estimated_per_chunk_latency,
                        'estimated_total_sequential_time_s': (estimated_per_chunk_latency * num_chunks) / 1000,
                        'cost': chunk_cost
                    }

                    total_conv_chunks += num_chunks
                    total_conv_duration += duration_s

                    simulated_stats[provider]['total_chunks'] += num_chunks
                    simulated_stats[provider]['total_cost'] += chunk_cost

                conv_stats['total_chunks'] = total_conv_chunks
                conv_stats['total_duration_s'] = total_conv_duration
                simulated_stats[provider]['conversations'].append(conv_stats)

        # Calculate averages
        for provider in ['openai', 'groq']:
            stats = simulated_stats[provider]

            # Average per-chunk latency across all files
            total_latency = 0
            file_count = 0
            for conv in stats['conversations']:
                for file_name, file_stats in conv['files'].items():
                    if 'estimated_per_chunk_latency_ms' in file_stats:
                        total_latency += file_stats['estimated_per_chunk_latency_ms']
                        file_count += 1

            stats['estimated_per_chunk_latency_ms'] = total_latency / file_count if file_count > 0 else 0
            stats['total_api_calls'] = stats['total_chunks']  # Each chunk = 1 API call

            # Estimate total sequential time
            total_seq_time = 0
            for conv in stats['conversations']:
                for file_name, file_stats in conv['files'].items():
                    if 'estimated_total_sequential_time_s' in file_stats:
                        total_seq_time += file_stats['estimated_total_sequential_time_s']
            stats['estimated_total_sequential_time_s'] = total_seq_time

        return simulated_stats

    def generate_report(self) -> Dict[str, Any]:
        """
        Generate comprehensive comparative report

        Returns:
            Dictionary with comparative analysis
        """
        # Get batch summary
        batch_summary = self.batch_data['summary']

        # Simulate chunked processing
        chunked_simulation = self.simulate_chunked_processing()

        # Build comparison
        report = {
            'metadata': {
                'timestamp': datetime.now().isoformat(),
                'batch_results_file': str(self.batch_results_path),
                'chunk_duration_ms': self.chunk_duration_ms,
                'num_conversations': self.batch_data['metadata']['num_conversations']
            },
            'batch_processing': {
                'openai': batch_summary['openai'],
                'groq': batch_summary['groq']
            },
            'chunked_simulation': chunked_simulation,
            'comparison': self._generate_comparison(batch_summary, chunked_simulation)
        }

        return report

    def _generate_comparison(self, batch_summary: Dict, chunked_sim: Dict) -> Dict[str, Any]:
        """Generate comparison metrics"""
        comparison = {}

        for provider in ['openai', 'groq']:
            batch = batch_summary[provider]
            chunked = chunked_sim[provider]

            # API calls comparison
            batch_api_calls = batch['total_files_processed']
            chunked_api_calls = chunked['total_api_calls']
            api_call_ratio = chunked_api_calls / batch_api_calls if batch_api_calls > 0 else 0

            # Cost comparison (should be same)
            cost_ratio = chunked['total_cost'] / batch['total_cost'] if batch['total_cost'] > 0 else 0

            # Latency comparison
            batch_avg_latency = batch['avg_latency_ms']
            chunked_avg_latency = chunked['estimated_per_chunk_latency_ms']
            latency_ratio = batch_avg_latency / chunked_avg_latency if chunked_avg_latency > 0 else 0

            # Real-time viability (chunks under 2 seconds)
            real_time_threshold_ms = 2000
            chunks_under_threshold = chunked_avg_latency < real_time_threshold_ms

            comparison[provider] = {
                'api_calls': {
                    'batch': batch_api_calls,
                    'chunked': chunked_api_calls,
                    'increase_ratio': api_call_ratio,
                    'increase_pct': (api_call_ratio - 1) * 100
                },
                'cost': {
                    'batch': batch['total_cost'],
                    'chunked': chunked['total_cost'],
                    'ratio': cost_ratio,
                    'note': 'Should be same (charged per audio duration, not per call)'
                },
                'latency': {
                    'batch_avg_ms': batch_avg_latency,
                    'batch_total_s': batch['total_latency'] / 1000,
                    'chunked_per_chunk_ms': chunked_avg_latency,
                    'chunked_total_sequential_s': chunked['estimated_total_sequential_time_s'],
                    'per_chunk_vs_batch_ratio': chunked_avg_latency / batch_avg_latency if batch_avg_latency > 0 else 0
                },
                'real_time_capability': {
                    'threshold_ms': real_time_threshold_ms,
                    'estimated_per_chunk_latency_ms': chunked_avg_latency,
                    'is_real_time_capable': chunks_under_threshold,
                    'note': 'Chunks must complete in <2s for real-time streaming'
                }
            }

        return comparison

    def print_report(self, report: Dict[str, Any]):
        """Print formatted report to console"""
        print("\n" + "="*80)
        print("STT COMPARATIVE ANALYSIS: BATCH vs CHUNK-BASED PROCESSING")
        print("="*80)
        print(f"\nConversations Analyzed: {report['metadata']['num_conversations']}")
        print(f"Chunk Duration: {report['metadata']['chunk_duration_ms']}ms ({report['metadata']['chunk_duration_ms']/1000}s)")
        print(f"Analysis Date: {report['metadata']['timestamp']}")

        for provider in ['openai', 'groq']:
            print(f"\n{'='*80}")
            print(f"{provider.upper()} - COMPARISON")
            print(f"{'='*80}")

            comp = report['comparison'][provider]

            # API Calls
            print(f"\n📞 API CALLS:")
            print(f"  Batch:   {comp['api_calls']['batch']:,} calls")
            print(f"  Chunked: {comp['api_calls']['chunked']:,} calls")
            print(f"  → {comp['api_calls']['increase_ratio']:.0f}x more API calls ({comp['api_calls']['increase_pct']:.0f}% increase)")

            # Cost
            print(f"\n💰 COST:")
            print(f"  Batch:   ${comp['cost']['batch']:.4f}")
            print(f"  Chunked: ${comp['cost']['chunked']:.4f}")
            print(f"  Ratio: {comp['cost']['ratio']:.2f}x")
            print(f"  Note: {comp['cost']['note']}")

            # Latency
            print(f"\n⏱️  LATENCY:")
            print(f"  Batch Processing:")
            print(f"    Avg per file: {comp['latency']['batch_avg_ms']:,.0f}ms ({comp['latency']['batch_avg_ms']/1000:.1f}s)")
            print(f"    Total time: {comp['latency']['batch_total_s']:.1f}s")
            print(f"  Chunked Processing (Estimated):")
            print(f"    Per chunk: {comp['latency']['chunked_per_chunk_ms']:.0f}ms ({comp['latency']['chunked_per_chunk_ms']/1000:.2f}s)")
            print(f"    Total sequential: {comp['latency']['chunked_total_sequential_s']:.1f}s")
            print(f"  → Chunk latency is {comp['latency']['per_chunk_vs_batch_ratio']:.2%} of batch latency")

            # Real-time capability
            print(f"\n🎙️  REAL-TIME CAPABILITY:")
            rt = comp['real_time_capability']
            print(f"  Threshold: <{rt['threshold_ms']}ms per chunk")
            print(f"  Estimated per-chunk latency: {rt['estimated_per_chunk_latency_ms']:.0f}ms")
            if rt['is_real_time_capable']:
                print(f"  ✅ CAPABLE of real-time streaming")
            else:
                print(f"  ❌ NOT capable of real-time streaming")
                print(f"     (Exceeds {rt['threshold_ms']}ms threshold by {rt['estimated_per_chunk_latency_ms'] - rt['threshold_ms']:.0f}ms)")
            print(f"  Note: {rt['note']}")

        # Overall recommendation
        print(f"\n{'='*80}")
        print("RECOMMENDATIONS")
        print(f"{'='*80}")

        groq_comp = report['comparison']['groq']
        openai_comp = report['comparison']['openai']

        print(f"\n1. API CALL VOLUME:")
        print(f"   Chunked approach requires ~{groq_comp['api_calls']['increase_ratio']:.0f}x more API calls")
        print(f"   This increases rate limit considerations and potential throttling")

        print(f"\n2. COST:")
        print(f"   ✅ Cost remains the same (charged per audio duration)")
        print(f"   Groq: ${groq_comp['cost']['chunked']:.4f}")
        print(f"   OpenAI: ${openai_comp['cost']['chunked']:.4f}")

        print(f"\n3. REAL-TIME VIABILITY:")
        if groq_comp['real_time_capability']['is_real_time_capable']:
            print(f"   ✅ Groq: SUITABLE for real-time streaming ({groq_comp['latency']['chunked_per_chunk_ms']:.0f}ms per chunk)")
        else:
            print(f"   ❌ Groq: NOT suitable for real-time streaming ({groq_comp['latency']['chunked_per_chunk_ms']:.0f}ms per chunk)")

        if openai_comp['real_time_capability']['is_real_time_capable']:
            print(f"   ✅ OpenAI: SUITABLE for real-time streaming ({openai_comp['latency']['chunked_per_chunk_ms']:.0f}ms per chunk)")
        else:
            print(f"   ❌ OpenAI: NOT suitable for real-time streaming ({openai_comp['latency']['chunked_per_chunk_ms']:.0f}ms per chunk)")

        print(f"\n4. RECOMMENDATION:")
        if groq_comp['real_time_capability']['is_real_time_capable']:
            print(f"   → Use Groq for production real-time streaming")
            print(f"     - Faster per-chunk latency ({groq_comp['latency']['chunked_per_chunk_ms']:.0f}ms)")
            print(f"     - Lower cost (${groq_comp['cost']['chunked']:.4f} vs ${openai_comp['cost']['chunked']:.4f})")
        else:
            print(f"   → Consider batch processing or explore other STT providers")
            print(f"     - Neither provider meets <2s real-time requirement")

    def save_report(self, report: Dict[str, Any], output_path: Path):
        """Save report to JSON file"""
        with open(output_path, 'w') as f:
            json.dump(report, f, indent=2)
        print(f"\n{'='*80}")
        print(f"Report saved to: {output_path}")
        print(f"{'='*80}\n")


def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(description='Generate STT comparative analysis report')
    parser.add_argument('--batch-results', type=str,
                        default='evaluation/results/stt_evaluation_results.json',
                        help='Path to batch STT evaluation results')
    parser.add_argument('--chunk-duration', type=int, default=2000,
                        help='Chunk duration in milliseconds (default: 2000ms)')
    parser.add_argument('--output', type=str,
                        default='evaluation/results/stt_comparative_analysis.json',
                        help='Output path for report')

    args = parser.parse_args()

    # Resolve paths
    batch_results_path = Path(args.batch_results)
    if not batch_results_path.is_absolute():
        batch_results_path = Path.cwd() / batch_results_path

    output_path = Path(args.output)
    if not output_path.is_absolute():
        output_path = Path.cwd() / output_path

    if not batch_results_path.exists():
        print(f"❌ Batch results file not found: {batch_results_path}")
        sys.exit(1)

    try:
        # Generate analysis
        analyzer = STTComparativeAnalyzer(batch_results_path, args.chunk_duration)
        report = analyzer.generate_report()

        # Print to console
        analyzer.print_report(report)

        # Save to file
        output_path.parent.mkdir(parents=True, exist_ok=True)
        analyzer.save_report(report, output_path)

    except Exception as e:
        print(f"\n❌ Analysis failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
