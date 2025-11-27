"""
Emotion and Intent Detection Evaluation using Production Implementation

Evaluates the quality of emotion and intent detection across models using
the existing production agent_assistant_service implementation.
"""
import json
import sys
import asyncio
import numpy as np
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime
import argparse

# Add parent directories to path
sys.path.append(str(Path(__file__).parent.parent.parent))


class NumpyEncoder(json.JSONEncoder):
    """Custom JSON encoder for numpy types"""
    def default(self, obj):
        if isinstance(obj, (np.integer, np.int64)):
            return int(obj)
        elif isinstance(obj, (np.floating, np.float64)):
            return float(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        return super().default(obj)


from app.services.agent_assistant_service import (
    get_emotion_intent_tools_anthropic,
    get_emotion_intent_tools_groq,
    get_emotion_intent_tools_openai,
    get_emotion_intent_system_prompt,
    format_tool_results
)
from app.services.llm_service import LLMServiceFactory
from evaluation.utils.dataset_loader import DatasetLoader


class EmotionIntentEvaluator:
    """Evaluator for emotion and intent detection using production services"""

    def __init__(self):
        self.models = ['anthropic', 'groq', 'openai']
        self.stats = {
            model: {
                'total_cost': 0.0,
                'total_latency': 0.0,
                'call_count': 0,
                'successful_extractions': 0,
                'failed_extractions': 0
            }
            for model in self.models
        }

    async def extract_emotion_intent(
        self,
        model_name: str,
        conversation: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Extract emotion and intent using direct LLM calls with focused tools

        Returns:
            {
                'intent': str or None,
                'emotions': List[Dict] or [],
                'latency_ms': float,
                'cost': float,
                'error': str or None
            }
        """
        try:
            import time
            import json

            # Format conversation messages
            turns = conversation.get('conversation', [])
            messages = []
            for turn in turns:
                role = turn.get("role", "customer")
                content = turn.get("content", "")
                messages.append({
                    "role": "user",
                    "content": f"[{role}]: {content}"
                })

            # Get system prompt and tools for this model
            system_prompt = get_emotion_intent_system_prompt()

            if model_name == 'anthropic':
                service = LLMServiceFactory.create_anthropic_service()
                tools = get_emotion_intent_tools_anthropic()
            elif model_name == 'groq':
                service = LLMServiceFactory.create_groq_service()
                tools = get_emotion_intent_tools_groq()
            elif model_name == 'openai':
                service = LLMServiceFactory.create_openai_service()
                tools = get_emotion_intent_tools_openai()
            else:
                raise ValueError(f"Unknown model: {model_name}")

            # Call LLM service
            start_time = time.time()
            result = await service.generate_response(
                messages=messages,
                tools=tools,
                system=system_prompt
            )
            latency_ms = (time.time() - start_time) * 1000

            # Extract tool calls based on provider format
            if model_name == 'anthropic':
                tool_uses = result.get('tool_uses', [])
                formatted_tools = [
                    {
                        "function": {
                            "name": tu.get("name"),
                            "arguments": json.dumps(tu.get("input", {}))
                        }
                    }
                    for tu in tool_uses
                ]
            else:  # groq and openai
                tool_calls = result.get('tool_calls', [])
                formatted_tools = tool_calls if tool_calls else []

            # Format and extract results
            analysis = format_tool_results(formatted_tools)
            intent = analysis.get('intent')
            emotions = analysis.get('emotions', [])

            # Calculate cost
            usage = result.get('usage', {})
            cost = self._estimate_cost(model_name, usage)

            # Update stats
            self.stats[model_name]['total_cost'] += cost
            self.stats[model_name]['total_latency'] += latency_ms
            self.stats[model_name]['call_count'] += 1
            self.stats[model_name]['successful_extractions'] += 1

            return {
                'intent': intent,
                'emotions': emotions,
                'latency_ms': latency_ms,
                'cost': cost,
                'error': None
            }

        except Exception as e:
            print(f"Error extracting emotion/intent with {model_name}: {str(e)}")
            self.stats[model_name]['failed_extractions'] += 1
            return {
                'intent': None,
                'emotions': [],
                'latency_ms': 0.0,
                'cost': 0.0,
                'error': str(e)
            }

    def _estimate_cost(self, model_name: str, usage: Dict) -> float:
        """Estimate cost based on token usage with model-specific pricing"""
        # Get current model from settings to determine correct pricing
        from app.core.config import settings

        # Determine pricing based on model name from settings
        pricing = {}

        # Anthropic pricing
        anthropic_model = settings.ANTHROPIC_MODEL.lower()
        if 'haiku' in anthropic_model:
            pricing['anthropic'] = {'input': 1.00 / 1_000_000, 'output': 5.00 / 1_000_000}
        else:  # sonnet
            pricing['anthropic'] = {'input': 3.00 / 1_000_000, 'output': 15.00 / 1_000_000}

        # OpenAI pricing
        openai_model = settings.OPENAI_MODEL.lower()
        if 'mini' in openai_model:
            pricing['openai'] = {'input': 0.15 / 1_000_000, 'output': 0.60 / 1_000_000}
        else:  # gpt-4o
            pricing['openai'] = {'input': 2.50 / 1_000_000, 'output': 10.00 / 1_000_000}

        # Groq pricing
        groq_model = settings.GROQ_MODEL.lower()
        if 'scout' in groq_model:
            pricing['groq'] = {'input': 0.11 / 1_000_000, 'output': 0.34 / 1_000_000}
        else:  # maverick
            pricing['groq'] = {'input': 0.20 / 1_000_000, 'output': 0.60 / 1_000_000}

        if model_name not in pricing:
            return 0.0

        # Handle different usage key formats
        input_tokens = usage.get('input_tokens') or usage.get('prompt_tokens', 0)
        output_tokens = usage.get('output_tokens') or usage.get('completion_tokens', 0)

        return (
            input_tokens * pricing[model_name]['input'] +
            output_tokens * pricing[model_name]['output']
        )

    async def evaluate_conversations(
        self,
        conversations: List[Dict[str, Any]],
        phase: str
    ) -> Dict[str, Any]:
        """Evaluate emotion and intent detection on multiple conversations"""

        print(f"\n{'='*70}")
        print(f"EMOTION & INTENT EVALUATION - {phase.upper()}")
        print(f"{'='*70}")
        print(f"Evaluating {len(conversations)} conversations...")
        print(f"Models: {', '.join(self.models)}")
        print(f"{'='*70}\n")

        results = []

        for idx, conversation in enumerate(conversations, 1):
            print(f"Processing conversation {idx}/{len(conversations)}...")

            conv_id = conversation.get('conversation_id', f'conv_{idx}')
            model_results = {}

            # Extract emotion/intent with all models in parallel
            tasks = []
            for model in self.models:
                task = self.extract_emotion_intent(model, conversation)
                tasks.append((model, task))

            # Wait for all models to complete
            for model, task in tasks:
                extraction = await task
                model_results[model] = extraction

            results.append({
                'conversation_id': conv_id,
                'model_results': model_results
            })

            # Print progress
            print(f"  ✓ Conversation {idx} complete")
            for model in self.models:
                res = model_results[model]
                intent = res['intent'] or 'None'
                emotion_count = len(res['emotions'])
                print(f"    {model}: Intent='{intent}', Emotions={emotion_count}, "
                      f"Latency={res['latency_ms']:.0f}ms")

        print(f"\n{'='*70}")
        print("EVALUATION COMPLETE")
        print(f"{'='*70}\n")

        # Calculate summary metrics
        summary = self._calculate_summary(results)

        return {
            'metadata': {
                'phase': phase,
                'num_conversations': len(conversations),
                'models': self.models,
                'timestamp': datetime.now().isoformat()
            },
            'conversations': results,
            'model_stats': self.stats,
            'summary': summary
        }

    def _calculate_summary(self, results: List[Dict]) -> Dict[str, Any]:
        """Calculate summary statistics"""
        summary = {}

        for model in self.models:
            intents = []
            emotion_counts = []

            for conv in results:
                res = conv['model_results'][model]
                if res['intent']:
                    intents.append(res['intent'])
                emotion_counts.append(len(res['emotions']))

            summary[model] = {
                'total_intents_detected': len(intents),
                'unique_intents': len(set(intents)),
                'avg_emotions_per_conversation': np.mean(emotion_counts) if emotion_counts else 0,
                'success_rate': (
                    self.stats[model]['successful_extractions'] /
                    self.stats[model]['call_count'] if self.stats[model]['call_count'] > 0 else 0
                )
            }

        return summary


async def main():
    parser = argparse.ArgumentParser(description='Evaluate emotion and intent detection')
    parser.add_argument('--num-conversations', type=int, default=20,
                       help='Number of conversations to evaluate')
    parser.add_argument('--phase', type=str, default='emotion_intent_phase1',
                       help='Phase name for saving results')

    args = parser.parse_args()

    # Load dataset
    print("Loading dataset...")
    loader = DatasetLoader()
    loader.load()

    # Get stratified sample
    conversations = loader.get_stratified_sample(
        n=args.num_conversations,
        by='length'
    )

    # Run evaluation
    evaluator = EmotionIntentEvaluator()
    results = await evaluator.evaluate_conversations(conversations, args.phase)

    # Save results
    output_dir = Path(__file__).parent.parent / 'results'
    output_dir.mkdir(exist_ok=True)
    output_file = output_dir / f'{args.phase}_results.json'

    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2, cls=NumpyEncoder)

    print(f"\n✓ Results saved to: {output_file}")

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


if __name__ == "__main__":
    asyncio.run(main())
