"""
Comprehensive evaluation for LARGE models
- Claude Sonnet 4.5
- GPT-4o
- Llama 4 Maverick (17B, 128e)

Runs both keyword extraction and emotion/intent detection evaluations.
"""
import json
import sys
import asyncio
import argparse
from pathlib import Path
from datetime import datetime

# Add parent directories to path
sys.path.append(str(Path(__file__).parent.parent.parent))

# Import after path setup
from app.core.config import settings
from app.services.llm_service import LLMServiceFactory
from evaluation.utils.dataset_loader import DatasetLoader
from evaluation.baseline.run_evaluation_integrated import IntegratedEvaluator
from evaluation.baseline.run_evaluation_emotion_intent import EmotionIntentEvaluator, NumpyEncoder


# Large model configurations
LARGE_MODELS = {
    'anthropic': 'claude-sonnet-4-5-20250929',
    'groq': 'meta-llama/llama-4-maverick-17b-128e-instruct',
    'openai': 'gpt-4o'
}


async def run_keyword_evaluation(num_conversations: int, phase_suffix: str):
    """Run keyword extraction evaluation with large models"""

    print("\n" + "="*70)
    print("KEYWORD EXTRACTION EVALUATION - LARGE MODELS")
    print("="*70)
    print(f"Models: {LARGE_MODELS}")
    print("="*70 + "\n")

    # Override settings
    settings.ANTHROPIC_MODEL = LARGE_MODELS['anthropic']
    settings.GROQ_MODEL = LARGE_MODELS['groq']
    settings.OPENAI_MODEL = LARGE_MODELS['openai']

    # Run evaluation
    evaluator = IntegratedEvaluator()
    evaluator.initialize_services()

    phase_name = f"large_models_keyword_{phase_suffix}"
    results = await evaluator.run_evaluation(
        num_conversations=num_conversations,
        phase=phase_name
    )

    # Save results
    output_dir = Path(__file__).parent.parent / 'results'
    output_dir.mkdir(exist_ok=True)
    output_file = output_dir / f'{phase_name}_results.json'

    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2, cls=NumpyEncoder)

    print(f"\n✓ Keyword results saved to: {output_file}")

    return results


async def run_emotion_intent_evaluation(num_conversations: int, phase_suffix: str):
    """Run emotion/intent detection evaluation with large models"""

    print("\n" + "="*70)
    print("EMOTION/INTENT DETECTION EVALUATION - LARGE MODELS")
    print("="*70)
    print(f"Models: {LARGE_MODELS}")
    print("="*70 + "\n")

    # Override settings
    settings.ANTHROPIC_MODEL = LARGE_MODELS['anthropic']
    settings.GROQ_MODEL = LARGE_MODELS['groq']
    settings.OPENAI_MODEL = LARGE_MODELS['openai']

    # Load dataset
    print("Loading dataset...")
    loader = DatasetLoader()
    loader.load()

    # Get stratified sample
    conversations = loader.get_stratified_sample(
        n=num_conversations,
        by='length'
    )

    # Run evaluation
    evaluator = EmotionIntentEvaluator()
    phase_name = f"large_models_emotion_intent_{phase_suffix}"
    results = await evaluator.evaluate_conversations(conversations, phase_name)

    # Save results
    output_dir = Path(__file__).parent.parent / 'results'
    output_dir.mkdir(exist_ok=True)
    output_file = output_dir / f'{phase_name}_results.json'

    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2, cls=NumpyEncoder)

    print(f"\n✓ Emotion/intent results saved to: {output_file}")

    # Print summary
    print(f"\n{'='*70}")
    print("SUMMARY STATISTICS")
    print(f"{'='*70}")

    for model in evaluator.models:
        stats = evaluator.stats[model]
        summary = results['summary'][model]
        avg_latency = stats['total_latency']/stats['call_count'] if stats['call_count'] > 0 else 0
        print(f"\n{model.upper()}:")
        print(f"  Total Cost: ${stats['total_cost']:.4f}")
        print(f"  Avg Latency: {avg_latency:.0f}ms")
        print(f"  Success Rate: {summary['success_rate']*100:.1f}%")
        print(f"  Intents Detected: {summary['total_intents_detected']}")
        print(f"  Unique Intents: {summary['unique_intents']}")
        print(f"  Avg Emotions/Conv: {summary['avg_emotions_per_conversation']:.1f}")

    return results


async def main():
    parser = argparse.ArgumentParser(
        description='Run comprehensive evaluation for large models'
    )
    parser.add_argument(
        '--num-conversations',
        type=int,
        default=50,
        help='Number of conversations to evaluate (default: 50)'
    )
    parser.add_argument(
        '--phase-suffix',
        type=str,
        default=datetime.now().strftime('%Y%m%d_%H%M'),
        help='Suffix for phase name (default: timestamp)'
    )
    parser.add_argument(
        '--eval-type',
        type=str,
        choices=['all', 'keyword', 'emotion'],
        default='all',
        help='Type of evaluation to run (default: all)'
    )

    args = parser.parse_args()

    print("\n" + "="*70)
    print("LARGE MODELS EVALUATION SUITE")
    print("="*70)
    print(f"Configuration:")
    print(f"  Conversations: {args.num_conversations}")
    print(f"  Phase suffix: {args.phase_suffix}")
    print(f"  Evaluation type: {args.eval_type}")
    print(f"\nModels:")
    for provider, model in LARGE_MODELS.items():
        print(f"  {provider}: {model}")
    print("="*70)

    try:
        # Run keyword extraction evaluation
        if args.eval_type in ['all', 'keyword']:
            keyword_results = await run_keyword_evaluation(
                args.num_conversations,
                args.phase_suffix
            )

        # Run emotion/intent evaluation
        if args.eval_type in ['all', 'emotion']:
            emotion_results = await run_emotion_intent_evaluation(
                args.num_conversations,
                args.phase_suffix
            )

        print("\n" + "="*70)
        print("✓ LARGE MODELS EVALUATION COMPLETE")
        print("="*70 + "\n")

    except Exception as e:
        print(f"\n❌ Evaluation failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
