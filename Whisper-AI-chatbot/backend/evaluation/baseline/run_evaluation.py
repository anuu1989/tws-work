"""
Main evaluation runner for inter-model consensus keyword extraction
"""
import sys
import json
import argparse
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from utils.dataset_loader import DatasetLoader
from utils.model_clients import create_clients
from prompts.keyword_extraction_prompt import create_extraction_prompt
from baseline.metrics_calculator import (
    calculate_pairwise_agreement,
    build_consensus,
    calculate_model_vs_consensus,
    aggregate_conversation_metrics,
    flatten_keywords,
)


class KeywordEvaluator:
    """Main evaluator for keyword extraction"""

    def __init__(self, output_dir: str = "results"):
        self.output_dir = Path(__file__).parent.parent / output_dir
        self.output_dir.mkdir(exist_ok=True)

        print("Initializing model clients...")
        self.clients = create_clients()
        print(f"✓ Initialized {len(self.clients)} model clients\n")

        self.results = {
            'metadata': {
                'timestamp': datetime.now().isoformat(),
                'models': list(self.clients.keys()),
            },
            'conversations': [],
            'aggregated_metrics': {},
            'model_stats': {},
        }

    def evaluate_conversation(
        self,
        conversation: List[Dict[str, str]],
        conversation_id: str
    ) -> Dict[str, Any]:
        """Evaluate a single conversation with all models"""

        print(f"\n{'='*60}")
        print(f"Evaluating conversation: {conversation_id[:8]}...")
        print(f"{'='*60}")

        # Create prompts
        system_prompt, user_prompt = create_extraction_prompt(conversation)

        # Extract keywords with each model
        model_results = {}

        for model_name, client in self.clients.items():
            print(f"\n[{model_name.upper()}] Extracting keywords...")

            try:
                keywords, latency, cost = client.extract_keywords(
                    system_prompt,
                    user_prompt
                )

                keyword_count = len(flatten_keywords(keywords))

                print(f"  ✓ Extracted {keyword_count} keywords")
                print(f"  ⏱ Latency: {latency:.0f}ms")
                print(f"  💰 Cost: ${cost:.6f}")

                model_results[model_name] = {
                    'keywords': keywords,
                    'latency_ms': latency,
                    'cost_usd': cost,
                    'keyword_count': keyword_count,
                }

            except Exception as e:
                print(f"  ✗ Error: {e}")
                model_results[model_name] = {
                    'error': str(e),
                    'keywords': {},
                    'latency_ms': 0,
                    'cost_usd': 0,
                    'keyword_count': 0,
                }

        # Calculate pairwise agreement
        print(f"\n{'─'*60}")
        print("Calculating pairwise agreement...")
        pairwise_agreement = calculate_pairwise_agreement(model_results)

        for pair_name, metrics in pairwise_agreement.items():
            print(f"  {pair_name}: "
                  f"Jaccard={metrics['jaccard']:.3f}, "
                  f"F1={metrics['f1']:.3f}, "
                  f"Overlap={metrics['overlap_count']}/{metrics['union_count']}")

        # Build consensus
        print(f"\n{'─'*60}")
        print("Building consensus...")
        consensus = build_consensus(model_results, threshold=2)

        print(f"  Strong consensus (3/3): {len(consensus['strong_consensus'])} keywords")
        print(f"  Moderate consensus (2/3): {len(consensus['moderate_consensus'])} keywords")
        print(f"  Total consensus (≥2/3): {len(consensus['all'])} keywords")

        # Calculate each model vs consensus
        print(f"\n{'─'*60}")
        print("Evaluating models vs consensus...")
        model_vs_consensus = {}

        for model_name, result in model_results.items():
            if 'error' not in result:
                metrics = calculate_model_vs_consensus(result['keywords'], consensus)
                model_vs_consensus[model_name] = metrics

                print(f"  {model_name.upper()}: "
                      f"F1={metrics['f1']:.3f}, "
                      f"P={metrics['precision']:.3f}, "
                      f"R={metrics['recall']:.3f}, "
                      f"Unique={metrics['unique_keywords']}")

        # Compile results
        conversation_result = {
            'conversation_id': conversation_id,
            'conversation_length': len(conversation),
            'conversation_chars': sum(len(turn['content']) for turn in conversation),
            'model_results': model_results,
            'pairwise_agreement': pairwise_agreement,
            'consensus': consensus,
            'model_vs_consensus': model_vs_consensus,
        }

        return conversation_result

    def evaluate_dataset(
        self,
        num_conversations: int = 20,
        sample_strategy: str = 'stratified',
        phase_name: str = 'phase1'
    ):
        """Evaluate multiple conversations"""

        print(f"\n{'='*60}")
        print(f"STARTING EVALUATION: {phase_name.upper()}")
        print(f"{'='*60}")
        print(f"Number of conversations: {num_conversations}")
        print(f"Sampling strategy: {sample_strategy}")
        print(f"Models: {list(self.clients.keys())}")
        print(f"{'='*60}\n")

        # Load dataset
        loader = DatasetLoader()
        loader.load()

        stats = loader.get_conversation_stats()
        print(f"Dataset loaded: {stats['total_conversations']} conversations")
        print(f"  Avg turns: {stats['avg_turns']:.1f}")
        print(f"  Avg characters: {stats['avg_characters']:.0f}\n")

        # Sample conversations
        if sample_strategy == 'stratified':
            conversations = loader.get_stratified_sample(num_conversations, by='length')
        else:
            conversations = loader.sample(num_conversations)

        print(f"Sampled {len(conversations)} conversations\n")

        # Evaluate each conversation
        for i, conv_data in enumerate(conversations, 1):
            print(f"\n{'#'*60}")
            print(f"CONVERSATION {i}/{len(conversations)}")
            print(f"{'#'*60}")

            result = self.evaluate_conversation(
                conv_data['conversation'],
                conv_data['id']
            )

            self.results['conversations'].append(result)

            # Show running totals
            print(f"\n{'─'*60}")
            print(f"Progress: {i}/{len(conversations)} conversations completed")

            for model_name, client in self.clients.items():
                stats = client.get_stats()
                print(f"  {model_name.upper()}: "
                      f"Total cost=${stats['total_cost']:.4f}, "
                      f"Avg latency={stats['avg_latency_ms']:.0f}ms")

        # Aggregate metrics
        print(f"\n{'='*60}")
        print("AGGREGATING METRICS")
        print(f"{'='*60}")

        self.results['aggregated_metrics'] = aggregate_conversation_metrics(
            self.results['conversations']
        )

        # Model stats
        for model_name, client in self.clients.items():
            self.results['model_stats'][model_name] = client.get_stats()

        # Save results
        output_file = self.output_dir / f"{phase_name}_results.json"
        with open(output_file, 'w') as f:
            json.dump(self.results, f, indent=2, default=str)

        print(f"\n✓ Results saved to: {output_file}")

        # Print summary
        self.print_summary()

        return self.results

    def print_summary(self):
        """Print evaluation summary"""

        print(f"\n{'='*60}")
        print("EVALUATION SUMMARY")
        print(f"{'='*60}\n")

        # Overall stats
        print(f"Total conversations: {len(self.results['conversations'])}")
        print(f"Models evaluated: {', '.join(self.results['metadata']['models'])}\n")

        # Model performance
        print("Model Statistics:")
        print(f"{'─'*60}")
        for model_name, stats in self.results['model_stats'].items():
            print(f"\n{model_name.upper()}:")
            print(f"  Total calls: {stats['total_calls']}")
            print(f"  Avg latency: {stats['avg_latency_ms']:.0f}ms")
            print(f"  Avg cost: ${stats['avg_cost']:.6f}")
            print(f"  Total cost: ${stats['total_cost']:.4f}")

        # Aggregated metrics
        if self.results['aggregated_metrics']:
            print(f"\n{'─'*60}")
            print("Aggregated Metrics:")
            print(f"{'─'*60}")

            for key, metrics in self.results['aggregated_metrics'].items():
                if 'vs_consensus' in key:
                    model_name = key.replace('_vs_consensus', '')
                    if 'avg_f1' in metrics:
                        print(f"\n{model_name.upper()} vs Consensus:")
                        print(f"  Avg F1: {metrics['avg_f1']:.3f} (±{metrics.get('std_f1', 0):.3f})")
                        print(f"  Avg Precision: {metrics['avg_precision']:.3f}")
                        print(f"  Avg Recall: {metrics['avg_recall']:.3f}")
                        print(f"  Avg Unique Keywords: {metrics.get('avg_unique_keywords', 0):.1f}")

                elif '_vs_' in key:
                    if 'avg_jaccard' in metrics:
                        print(f"\n{key}:")
                        print(f"  Avg Jaccard: {metrics['avg_jaccard']:.3f} (±{metrics.get('std_jaccard', 0):.3f})")
                        print(f"  Avg F1: {metrics['avg_f1']:.3f}")

        print(f"\n{'='*60}\n")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='Run keyword extraction evaluation')
    parser.add_argument(
        '--num-conversations',
        type=int,
        default=20,
        help='Number of conversations to evaluate (default: 20)'
    )
    parser.add_argument(
        '--phase',
        type=str,
        default='phase1',
        help='Phase name for output file (default: phase1)'
    )
    parser.add_argument(
        '--sample-strategy',
        type=str,
        choices=['stratified', 'random'],
        default='stratified',
        help='Sampling strategy (default: stratified)'
    )

    args = parser.parse_args()

    # Run evaluation
    evaluator = KeywordEvaluator()
    evaluator.evaluate_dataset(
        num_conversations=args.num_conversations,
        sample_strategy=args.sample_strategy,
        phase_name=args.phase
    )


if __name__ == "__main__":
    main()
