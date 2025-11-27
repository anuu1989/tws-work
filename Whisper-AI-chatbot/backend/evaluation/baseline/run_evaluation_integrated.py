"""
Integrated evaluation runner using production LLMService classes
This evaluates the actual production keyword extraction flow
"""
import json
import sys
import asyncio
import numpy as np
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime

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

from app.services.llm_service import LLMServiceFactory, LLMService
from evaluation.utils.dataset_loader import DatasetLoader
from evaluation.baseline.metrics_calculator import (
    calculate_pairwise_agreement,
    build_consensus,
    calculate_model_vs_consensus,
    aggregate_conversation_metrics
)


# Keyword extraction tool schema for structured output
KEYWORD_EXTRACTION_TOOL = {
    "name": "extract_keywords",
    "description": "Extract and categorize keywords from a financial hardship conversation",
    "input_schema": {
        "type": "object",
        "properties": {
            "financial_distress": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Keywords indicating financial distress (e.g., 'can't afford', 'struggling')"
            },
            "crisis_risk": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Keywords indicating crisis or high risk (e.g., 'foreclosure', 'eviction')"
            },
            "requested_actions": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Specific actions requested by user (e.g., 'payment plan', 'hardship program')"
            },
            "life_events": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Life events causing hardship (e.g., 'job loss', 'medical emergency')"
            },
            "emotional_state": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Emotional state indicators (e.g., 'anxious', 'desperate')"
            },
            "account_financial": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Account/financial terms (e.g., 'mortgage', 'credit card')"
            }
        },
        "required": [
            "financial_distress",
            "crisis_risk",
            "requested_actions",
            "life_events",
            "emotional_state",
            "account_financial"
        ]
    }
}


SYSTEM_PROMPT = """You are an expert at analyzing financial hardship conversations and extracting relevant keywords.

Your task is to analyze the conversation and extract keywords in the following categories:
1. Financial Distress: Keywords indicating financial struggle
2. Crisis/Risk: Keywords indicating urgent crisis or high-risk situations
3. Requested Actions: Specific relief or assistance requested
4. Life Events: Major life events causing hardship
5. Emotional State: Words indicating emotional/mental state
6. Account/Financial: Account types, financial products mentioned

Guidelines:
- Extract exact phrases from the conversation (2-5 words max per keyword)
- Normalize similar phrases (e.g., "can't afford" and "cannot afford" → "can't afford")
- Focus on meaningful keywords, not filler words
- Each keyword should appear in only ONE category (the most relevant one)
- If a category has no keywords, return an empty array

Use the extract_keywords tool to return your results."""


class IntegratedEvaluator:
    """Evaluator using production LLM services"""

    def __init__(self):
        self.services: Dict[str, LLMService] = {}
        # Default pricing - will be updated based on actual models
        self.pricing = {
            'anthropic': {'input': 3.00 / 1_000_000, 'output': 15.00 / 1_000_000},
            'openai': {'input': 2.50 / 1_000_000, 'output': 10.00 / 1_000_000},
            'groq': {'input': 0.11 / 1_000_000, 'output': 0.34 / 1_000_000}
        }
        self.stats = {
            'anthropic': {'total_cost': 0.0, 'total_latency': 0.0, 'call_count': 0},
            'openai': {'total_cost': 0.0, 'total_latency': 0.0, 'call_count': 0},
            'groq': {'total_cost': 0.0, 'total_latency': 0.0, 'call_count': 0}
        }

    def initialize_services(self):
        """Initialize production LLM services"""
        print("\nInitializing production LLM services...")

        try:
            self.services['anthropic'] = LLMServiceFactory.create_anthropic_service()
            print("✓ Anthropic service initialized")
        except Exception as e:
            print(f"✗ Anthropic service failed: {e}")

        try:
            self.services['openai'] = LLMServiceFactory.create_openai_service()
            print("✓ OpenAI service initialized")
        except Exception as e:
            print(f"✗ OpenAI service failed: {e}")

        try:
            self.services['groq'] = LLMServiceFactory.create_groq_service()
            print("✓ Groq service initialized")
        except Exception as e:
            print(f"✗ Groq service failed: {e}")

        if not self.services:
            raise RuntimeError("No LLM services could be initialized")

        print(f"✓ Initialized {len(self.services)} services\n")

        # Update pricing based on actual models
        self._update_pricing()

    def _update_pricing(self):
        """Update pricing based on actual model names"""
        for provider, service in self.services.items():
            model_name = service.get_model_name().lower()

            # Anthropic models
            if 'haiku' in model_name:
                self.pricing['anthropic'] = {'input': 1.00 / 1_000_000, 'output': 5.00 / 1_000_000}
            elif 'sonnet' in model_name:
                self.pricing['anthropic'] = {'input': 3.00 / 1_000_000, 'output': 15.00 / 1_000_000}

            # OpenAI models
            if 'gpt-4o-mini' in model_name:
                self.pricing['openai'] = {'input': 0.15 / 1_000_000, 'output': 0.60 / 1_000_000}
            elif 'gpt-4o' in model_name:
                self.pricing['openai'] = {'input': 2.50 / 1_000_000, 'output': 10.00 / 1_000_000}

            # Groq models
            if 'scout' in model_name:
                self.pricing['groq'] = {'input': 0.11 / 1_000_000, 'output': 0.34 / 1_000_000}
            elif 'maverick' in model_name:
                self.pricing['groq'] = {'input': 0.20 / 1_000_000, 'output': 0.60 / 1_000_000}

        print("Updated pricing (per 1M tokens):")
        for provider in self.services.keys():
            rates = self.pricing[provider]
            print(f"  {provider}: ${rates['input']*1_000_000:.2f} input / ${rates['output']*1_000_000:.2f} output")

    async def extract_keywords_anthropic(
        self,
        conversation: Dict[str, Any]
    ) -> tuple[Dict[str, List[str]], float, float]:
        """Extract keywords using Anthropic service with tool calling"""
        import time

        start_time = time.time()

        # Format conversation for API
        user_prompt = self._format_conversation(conversation)
        messages = [{"role": "user", "content": user_prompt}]

        # Call Anthropic with tool
        response = await self.services['anthropic'].generate_response(
            messages=messages,
            tools=[KEYWORD_EXTRACTION_TOOL],
            system=SYSTEM_PROMPT
        )

        latency_ms = (time.time() - start_time) * 1000

        # Extract keywords from tool use
        keywords = {}
        if response.get('tool_uses'):
            keywords = response['tool_uses'][0]['input']

        # Calculate cost
        usage = response['usage']
        cost = (
            usage['input_tokens'] * self.pricing['anthropic']['input'] +
            usage['output_tokens'] * self.pricing['anthropic']['output']
        )

        return keywords, latency_ms, cost

    async def extract_keywords_openai_groq(
        self,
        service_name: str,
        conversation: Dict[str, Any]
    ) -> tuple[Dict[str, List[str]], float, float]:
        """Extract keywords using OpenAI/Groq service with tool calling"""
        import time

        start_time = time.time()

        # Format conversation for API
        user_prompt = self._format_conversation(conversation)
        messages = [{"role": "user", "content": user_prompt}]

        # Convert Anthropic tool schema to OpenAI/Groq format
        tool = {
            "type": "function",
            "function": {
                "name": KEYWORD_EXTRACTION_TOOL["name"],
                "description": KEYWORD_EXTRACTION_TOOL["description"],
                "parameters": KEYWORD_EXTRACTION_TOOL["input_schema"]
            }
        }

        # Call service with tool
        response = await self.services[service_name].generate_response(
            messages=messages,
            tools=[tool],
            system=SYSTEM_PROMPT
        )

        latency_ms = (time.time() - start_time) * 1000

        # Extract keywords from tool call
        keywords = {}
        if response.get('tool_calls'):
            import json
            tool_call = response['tool_calls'][0]
            keywords = json.loads(tool_call['function']['arguments'])

        # Calculate cost
        usage = response['usage']
        cost = (
            usage['prompt_tokens'] * self.pricing[service_name]['input'] +
            usage['completion_tokens'] * self.pricing[service_name]['output']
        )

        return keywords, latency_ms, cost

    def _format_conversation(self, conversation: Dict[str, Any]) -> str:
        """Format conversation for keyword extraction"""
        # Handle both 'turns' and 'conversation' fields
        turns = conversation.get('turns') or conversation.get('conversation', [])
        formatted = "Conversation:\n\n"

        for i, turn in enumerate(turns, 1):
            role = "User" if turn['role'] == 'user' else "Assistant"
            formatted += f"{role}: {turn['content']}\n\n"

        return formatted.strip()

    def _flatten_keywords(self, keywords_dict: Dict[str, List[str]]) -> List[str]:
        """Flatten nested keyword dict to list"""
        keywords = []
        for category, kw_list in keywords_dict.items():
            keywords.extend(kw_list)
        return keywords

    async def evaluate_conversation(
        self,
        conversation: Dict[str, Any],
        conv_index: int,
        total_convs: int
    ) -> Dict[str, Any]:
        """Evaluate a single conversation with all models"""

        # Handle both 'id' and 'conversation_id' fields
        conv_id = conversation.get('conversation_id') or conversation.get('id', 'unknown')
        # Handle both 'turns' and 'conversation' fields
        turns = conversation.get('turns') or conversation.get('conversation', [])

        print(f"\n{'#'*60}")
        print(f"CONVERSATION {conv_index}/{total_convs}")
        print(f"{'#'*60}\n")
        print(f"{'='*60}")
        print(f"Evaluating conversation: {conv_id[:8]}...")
        print(f"{'='*60}\n")

        results = {
            'conversation_id': conv_id,
            'conversation_length': len(turns),
            'conversation_chars': sum(len(t['content']) for t in turns),
            'model_results': {}
        }

        # Extract keywords from each model
        for model_name in self.services.keys():
            print(f"[{model_name.upper()}] Extracting keywords...")

            try:
                if model_name == 'anthropic':
                    keywords, latency, cost = await self.extract_keywords_anthropic(conversation)
                else:
                    keywords, latency, cost = await self.extract_keywords_openai_groq(
                        model_name, conversation
                    )

                # Count keywords
                keyword_list = self._flatten_keywords(keywords)
                keyword_count = len(keyword_list)

                print(f"  ✓ Extracted {keyword_count} keywords")
                print(f"  ⏱ Latency: {latency:.0f}ms")
                print(f"  💰 Cost: ${cost:.6f}\n")

                results['model_results'][model_name] = {
                    'keywords': keywords,
                    'latency_ms': latency,
                    'cost_usd': cost,
                    'keyword_count': keyword_count
                }

                # Update stats
                self.stats[model_name]['total_cost'] += cost
                self.stats[model_name]['total_latency'] += latency
                self.stats[model_name]['call_count'] += 1

            except Exception as e:
                print(f"  ✗ Error: {e}\n")
                continue

        # Calculate pairwise agreement
        print(f"{'─'*60}")
        print("Calculating pairwise agreement...")

        pairwise = calculate_pairwise_agreement(results['model_results'])

        for pair_key, metrics in pairwise.items():
            print(f"  {pair_key}: Jaccard={metrics['jaccard']:.3f}, "
                  f"F1={metrics['f1']:.3f}, "
                  f"Overlap={metrics['overlap_count']}/{metrics['union_count']}")

        results['pairwise_agreement'] = pairwise

        # Build consensus
        print(f"\n{'─'*60}")
        print("Building consensus...")

        consensus = build_consensus(results['model_results'])
        results['consensus'] = consensus

        print(f"  Strong consensus (3/3): {len(consensus['strong_consensus'])} keywords")
        print(f"  Moderate consensus (2/3): {len(consensus['moderate_consensus'])} keywords")
        print(f"  Total consensus (≥2/3): {len(consensus['all'])} keywords")

        # Evaluate each model vs consensus
        print(f"\n{'─'*60}")
        print("Evaluating models vs consensus...")

        model_vs_consensus = {}
        for model in results['model_results'].keys():
            model_keywords = results['model_results'][model]['keywords']
            metrics = calculate_model_vs_consensus(model_keywords, consensus)
            model_vs_consensus[model] = metrics

            print(f"  {model.upper()}: F1={metrics['f1']:.3f}, "
                  f"P={metrics['precision']:.3f}, "
                  f"R={metrics['recall']:.3f}, "
                  f"Unique={metrics['unique_keywords']}")

        results['model_vs_consensus'] = model_vs_consensus

        # Progress summary
        print(f"\n{'─'*60}")
        print(f"Progress: {conv_index}/{total_convs} conversations completed")
        for model in results['model_results'].keys():
            stats = self.stats[model]
            avg_latency = stats['total_latency'] / stats['call_count']
            print(f"  {model.upper()}: Total cost=${stats['total_cost']:.4f}, "
                  f"Avg latency={avg_latency:.0f}ms")

        return results

    async def run_evaluation(
        self,
        num_conversations: int = 20,
        phase: str = "integrated_test"
    ) -> Dict[str, Any]:
        """Run full evaluation"""

        print(f"\n{'='*60}")
        print(f"STARTING INTEGRATED EVALUATION: {phase.upper()}")
        print(f"{'='*60}")
        print(f"Number of conversations: {num_conversations}")
        print(f"Using production LLMService classes")
        print(f"Models: {list(self.services.keys())}")
        print(f"{'='*60}\n")

        # Load conversations
        loader = DatasetLoader()
        loader.load()

        # Get stratified sample
        sampled = loader.get_stratified_sample(num_conversations, by='length')

        stats = loader.get_conversation_stats()
        print(f"Dataset loaded: {stats['total_conversations']} conversations")
        print(f"  Avg turns: {stats['avg_turns']:.1f}")
        print(f"  Avg characters: {stats['avg_characters']:.0f}\n")
        print(f"Sampled {len(sampled)} conversations\n")

        # Evaluate each conversation
        conversation_results = []
        for i, conv in enumerate(sampled, 1):
            result = await self.evaluate_conversation(conv, i, len(sampled))
            conversation_results.append(result)

        # Aggregate metrics
        print(f"\n{'='*60}")
        print("CALCULATING AGGREGATED METRICS")
        print(f"{'='*60}\n")

        aggregated = aggregate_conversation_metrics(conversation_results)

        # Compile final results
        results = {
            'metadata': {
                'timestamp': datetime.now().isoformat(),
                'phase': phase,
                'num_conversations': num_conversations,
                'evaluation_type': 'integrated',
                'models': list(self.services.keys())
            },
            'conversations': conversation_results,
            'aggregated_metrics': aggregated,
            'model_stats': {}
        }

        # Add model stats
        for model, service in self.services.items():
            stats = self.stats[model]
            results['model_stats'][model] = {
                'model': service.get_model_name(),
                'total_calls': stats['call_count'],
                'total_cost': stats['total_cost'],
                'total_latency_ms': stats['total_latency'],
                'avg_latency_ms': stats['total_latency'] / stats['call_count'] if stats['call_count'] > 0 else 0,
                'avg_cost': stats['total_cost'] / stats['call_count'] if stats['call_count'] > 0 else 0
            }

        return results

    def save_results(self, results: Dict[str, Any], phase: str):
        """Save evaluation results"""
        output_dir = Path(__file__).parent.parent / 'results'
        output_dir.mkdir(exist_ok=True)

        output_file = output_dir / f'{phase}_results.json'

        with open(output_file, 'w') as f:
            json.dump(results, f, indent=2, cls=NumpyEncoder)

        print(f"\n{'='*60}")
        print(f"EVALUATION COMPLETE!")
        print(f"{'='*60}")
        print(f"Results saved to: {output_file}")
        print(f"\nGenerate detailed report with:")
        print(f"  python evaluation/baseline/generate_detailed_report.py --phase {phase}")
        print(f"{'='*60}\n")


async def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(description='Run integrated evaluation using production services')
    parser.add_argument('--num-conversations', type=int, default=20, help='Number of conversations to evaluate')
    parser.add_argument('--phase', type=str, default='integrated_test', help='Phase name for results file')
    args = parser.parse_args()

    try:
        evaluator = IntegratedEvaluator()
        evaluator.initialize_services()

        results = await evaluator.run_evaluation(
            num_conversations=args.num_conversations,
            phase=args.phase
        )

        evaluator.save_results(results, args.phase)

    except Exception as e:
        print(f"\n❌ Evaluation failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
