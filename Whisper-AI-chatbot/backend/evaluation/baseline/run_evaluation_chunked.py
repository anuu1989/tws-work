"""
Chunked evaluation runner - processes conversations in 4-turn increments
This simulates real-time streaming behavior and tests keyword evolution
"""
import json
import sys
import asyncio
import numpy as np
from pathlib import Path
from typing import Dict, Any, List, Tuple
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
    aggregate_conversation_metrics,
    flatten_keywords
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


class ChunkedEvaluator:
    """Evaluator that processes conversations in 4-turn chunks"""

    def __init__(self, chunk_size: int = 4):
        self.chunk_size = chunk_size
        self.services: Dict[str, LLMService] = {}
        self.pricing = {
            'anthropic': {
                'input': 3.00 / 1_000_000,
                'output': 15.00 / 1_000_000
            },
            'openai': {
                'input': 2.50 / 1_000_000,
                'output': 10.00 / 1_000_000
            },
            'groq': {
                'input': 0.11 / 1_000_000,
                'output': 0.34 / 1_000_000
            }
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

    def chunk_conversation(self, turns: List[Dict[str, str]]) -> List[List[Dict[str, str]]]:
        """Split conversation into chunks"""
        chunks = []
        for i in range(0, len(turns), self.chunk_size):
            chunk = turns[i:i + self.chunk_size]
            chunks.append(chunk)
        return chunks

    async def extract_keywords_anthropic(
        self,
        turns: List[Dict[str, str]]
    ) -> tuple[Dict[str, List[str]], float, float]:
        """Extract keywords using Anthropic service with tool calling"""
        import time

        start_time = time.time()

        # Format conversation for API
        user_prompt = self._format_turns(turns)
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
        turns: List[Dict[str, str]]
    ) -> tuple[Dict[str, List[str]], float, float]:
        """Extract keywords using OpenAI/Groq service with tool calling"""
        import time

        start_time = time.time()

        # Format conversation for API
        user_prompt = self._format_turns(turns)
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

    def _format_turns(self, turns: List[Dict[str, str]]) -> str:
        """Format conversation turns for keyword extraction"""
        formatted = "Conversation:\n\n"

        for turn in turns:
            role = "User" if turn['role'] == 'user' else "Assistant"
            formatted += f"{role}: {turn['content']}\n\n"

        return formatted.strip()

    def _flatten_keywords(self, keywords_dict: Dict[str, List[str]]) -> List[str]:
        """Flatten nested keyword dict to list"""
        keywords = []
        for category, kw_list in keywords_dict.items():
            keywords.extend(kw_list)
        return keywords

    def calculate_keyword_evolution_metrics(
        self,
        chunks_results: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Calculate metrics about how keywords evolve across chunks

        Returns metrics like:
        - Keyword stability (what % of keywords persist)
        - False positive rate (keywords that appear then disappear)
        - Convergence rate (how quickly keywords stabilize)
        """
        if not chunks_results:
            return {}

        # Track keyword appearance across chunks for each model
        evolution_metrics = {}

        for model in self.services.keys():
            # Collect keywords from each chunk
            chunk_keywords = []
            for chunk_result in chunks_results:
                if model in chunk_result['model_results']:
                    kw_set = set(self._flatten_keywords(
                        chunk_result['model_results'][model]['keywords']
                    ))
                    chunk_keywords.append(kw_set)

            if not chunk_keywords:
                continue

            # Calculate stability metrics
            final_keywords = chunk_keywords[-1] if chunk_keywords else set()

            # Keywords that appeared early but disappeared
            early_keywords = chunk_keywords[0] if len(chunk_keywords) > 0 else set()
            false_positives = early_keywords - final_keywords

            # Keywords that appeared in multiple chunks (stable)
            all_keywords = set()
            for kw_set in chunk_keywords:
                all_keywords.update(kw_set)

            # Count how many chunks each keyword appears in
            keyword_appearances = {}
            for keyword in all_keywords:
                appearances = sum(1 for kw_set in chunk_keywords if keyword in kw_set)
                keyword_appearances[keyword] = appearances

            # Stable keywords (appear in 50%+ of chunks)
            stable_threshold = max(1, len(chunk_keywords) // 2)
            stable_keywords = {
                kw for kw, count in keyword_appearances.items()
                if count >= stable_threshold
            }

            # New keywords in final chunk (late discoveries)
            late_keywords = final_keywords - early_keywords if len(chunk_keywords) > 1 else set()

            evolution_metrics[model] = {
                'total_chunks': len(chunk_keywords),
                'final_keyword_count': len(final_keywords),
                'stable_keyword_count': len(stable_keywords),
                'stability_rate': len(stable_keywords) / len(final_keywords) if final_keywords else 0,
                'false_positive_count': len(false_positives),
                'false_positive_rate': len(false_positives) / len(early_keywords) if early_keywords else 0,
                'late_keyword_count': len(late_keywords),
                'late_discovery_rate': len(late_keywords) / len(final_keywords) if final_keywords else 0,
                'convergence_chunk': self._find_convergence_chunk(chunk_keywords),
            }

        return evolution_metrics

    def _find_convergence_chunk(self, chunk_keywords: List[set]) -> int:
        """Find the chunk index where keywords stabilize (stop changing significantly)"""
        if len(chunk_keywords) < 2:
            return 0

        # Calculate Jaccard similarity between consecutive chunks
        for i in range(1, len(chunk_keywords)):
            prev_kw = chunk_keywords[i-1]
            curr_kw = chunk_keywords[i]

            if not prev_kw and not curr_kw:
                continue

            intersection = len(prev_kw & curr_kw)
            union = len(prev_kw | curr_kw)
            similarity = intersection / union if union > 0 else 0

            # If similarity > 0.8, consider it converged
            if similarity >= 0.8:
                return i

        return len(chunk_keywords) - 1

    async def evaluate_conversation_chunked(
        self,
        conversation: Dict[str, Any],
        conv_index: int,
        total_convs: int
    ) -> Dict[str, Any]:
        """Evaluate a conversation by processing it in chunks"""

        # Handle both 'id' and 'conversation_id' fields
        conv_id = conversation.get('conversation_id') or conversation.get('id', 'unknown')
        # Handle both 'turns' and 'conversation' fields
        turns = conversation.get('turns') or conversation.get('conversation', [])

        print(f"\n{'#'*60}")
        print(f"CONVERSATION {conv_index}/{total_convs}")
        print(f"{'#'*60}\n")
        print(f"{'='*60}")
        print(f"Evaluating conversation: {conv_id[:8]}...")
        print(f"  Total turns: {len(turns)}")

        # Split into chunks
        chunks = self.chunk_conversation(turns)
        print(f"  Number of chunks: {len(chunks)}")
        print(f"{'='*60}\n")

        results = {
            'conversation_id': conv_id,
            'conversation_length': len(turns),
            'chunk_count': len(chunks),
            'chunk_size': self.chunk_size,
            'chunks': []
        }

        # Process each chunk cumulatively (simulating streaming behavior)
        cumulative_turns = []

        for chunk_idx, chunk in enumerate(chunks, 1):
            cumulative_turns.extend(chunk)

            print(f"{'─'*60}")
            print(f"CHUNK {chunk_idx}/{len(chunks)} (cumulative: {len(cumulative_turns)} turns)")
            print(f"{'─'*60}\n")

            chunk_result = {
                'chunk_number': chunk_idx,
                'chunk_turns': len(chunk),
                'cumulative_turns': len(cumulative_turns),
                'model_results': {}
            }

            # Extract keywords from each model
            for model_name in self.services.keys():
                print(f"[{model_name.upper()}] Extracting keywords...")

                try:
                    if model_name == 'anthropic':
                        keywords, latency, cost = await self.extract_keywords_anthropic(cumulative_turns)
                    else:
                        keywords, latency, cost = await self.extract_keywords_openai_groq(
                            model_name, cumulative_turns
                        )

                    # Count keywords
                    keyword_list = self._flatten_keywords(keywords)
                    keyword_count = len(keyword_list)

                    print(f"  ✓ Extracted {keyword_count} keywords")
                    print(f"  ⏱ Latency: {latency:.0f}ms")
                    print(f"  💰 Cost: ${cost:.6f}\n")

                    chunk_result['model_results'][model_name] = {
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

            # Calculate pairwise agreement for this chunk
            print(f"{'─'*60}")
            print("Calculating pairwise agreement for this chunk...")

            pairwise = calculate_pairwise_agreement(chunk_result['model_results'])

            for pair_key, metrics in pairwise.items():
                print(f"  {pair_key}: Jaccard={metrics['jaccard']:.3f}, "
                      f"F1={metrics['f1']:.3f}")

            chunk_result['pairwise_agreement'] = pairwise

            results['chunks'].append(chunk_result)

        # Calculate evolution metrics across all chunks
        print(f"\n{'='*60}")
        print("ANALYZING KEYWORD EVOLUTION")
        print(f"{'='*60}\n")

        evolution_metrics = self.calculate_keyword_evolution_metrics(results['chunks'])

        for model, metrics in evolution_metrics.items():
            print(f"{model.upper()}:")
            print(f"  Final keywords: {metrics['final_keyword_count']}")
            print(f"  Stable keywords: {metrics['stable_keyword_count']} ({metrics['stability_rate']:.1%})")
            print(f"  False positives: {metrics['false_positive_count']} ({metrics['false_positive_rate']:.1%})")
            print(f"  Late discoveries: {metrics['late_keyword_count']} ({metrics['late_discovery_rate']:.1%})")
            print(f"  Converged at chunk: {metrics['convergence_chunk']}/{metrics['total_chunks']}\n")

        results['evolution_metrics'] = evolution_metrics

        # Progress summary
        print(f"{'─'*60}")
        print(f"Progress: {conv_index}/{total_convs} conversations completed")
        for model in self.services.keys():
            stats = self.stats[model]
            avg_latency = stats['total_latency'] / stats['call_count'] if stats['call_count'] > 0 else 0
            print(f"  {model.upper()}: Total cost=${stats['total_cost']:.4f}, "
                  f"Avg latency={avg_latency:.0f}ms, "
                  f"API calls={stats['call_count']}")

        return results

    async def run_evaluation(
        self,
        num_conversations: int = 20,
        phase: str = "chunked_test"
    ) -> Dict[str, Any]:
        """Run chunked evaluation"""

        print(f"\n{'='*60}")
        print(f"STARTING CHUNKED EVALUATION: {phase.upper()}")
        print(f"{'='*60}")
        print(f"Number of conversations: {num_conversations}")
        print(f"Chunk size: {self.chunk_size} turns")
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
            result = await self.evaluate_conversation_chunked(conv, i, len(sampled))
            conversation_results.append(result)

        # Compile final results
        results = {
            'metadata': {
                'timestamp': datetime.now().isoformat(),
                'phase': phase,
                'num_conversations': num_conversations,
                'evaluation_type': 'chunked',
                'chunk_size': self.chunk_size,
                'models': list(self.services.keys())
            },
            'conversations': conversation_results,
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

        # Calculate aggregate evolution metrics
        print(f"\n{'='*60}")
        print("AGGREGATE EVOLUTION METRICS")
        print(f"{'='*60}\n")

        aggregate_evolution = {}
        for model in self.services.keys():
            all_stability_rates = []
            all_false_positive_rates = []
            all_convergence_chunks = []

            for conv in conversation_results:
                if 'evolution_metrics' in conv and model in conv['evolution_metrics']:
                    metrics = conv['evolution_metrics'][model]
                    all_stability_rates.append(metrics['stability_rate'])
                    all_false_positive_rates.append(metrics['false_positive_rate'])
                    all_convergence_chunks.append(metrics['convergence_chunk'])

            if all_stability_rates:
                aggregate_evolution[model] = {
                    'avg_stability_rate': np.mean(all_stability_rates),
                    'avg_false_positive_rate': np.mean(all_false_positive_rates),
                    'avg_convergence_chunk': np.mean(all_convergence_chunks),
                    'median_convergence_chunk': np.median(all_convergence_chunks)
                }

                print(f"{model.upper()}:")
                print(f"  Avg stability: {aggregate_evolution[model]['avg_stability_rate']:.1%}")
                print(f"  Avg false positives: {aggregate_evolution[model]['avg_false_positive_rate']:.1%}")
                print(f"  Avg convergence chunk: {aggregate_evolution[model]['avg_convergence_chunk']:.1f}")
                print()

        results['aggregate_evolution_metrics'] = aggregate_evolution

        return results

    def save_results(self, results: Dict[str, Any], phase: str):
        """Save evaluation results"""
        output_dir = Path(__file__).parent.parent / 'results'
        output_dir.mkdir(exist_ok=True)

        output_file = output_dir / f'{phase}_results.json'

        with open(output_file, 'w') as f:
            json.dump(results, f, indent=2, cls=NumpyEncoder)

        print(f"\n{'='*60}")
        print(f"CHUNKED EVALUATION COMPLETE!")
        print(f"{'='*60}")
        print(f"Results saved to: {output_file}")
        print(f"\nKey Insights:")
        print(f"  - Processed {results['metadata']['num_conversations']} conversations")
        print(f"  - Chunk size: {results['metadata']['chunk_size']} turns")
        print(f"  - Total API calls: {sum(s['total_calls'] for s in results['model_stats'].values())}")
        print(f"{'='*60}\n")


async def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(description='Run chunked evaluation with production services')
    parser.add_argument('--num-conversations', type=int, default=20, help='Number of conversations to evaluate')
    parser.add_argument('--phase', type=str, default='chunked_test', help='Phase name for results file')
    parser.add_argument('--chunk-size', type=int, default=4, help='Number of turns per chunk (default: 4)')
    args = parser.parse_args()

    try:
        evaluator = ChunkedEvaluator(chunk_size=args.chunk_size)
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
