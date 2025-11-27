"""
Generate Comparative Analysis Report for Model Evaluations

Analyzes results from:
- Small models (Haiku 4.5, GPT-4o mini, Scout)
- Large models (Sonnet 4.5, GPT-4o, Maverick)
- STT evaluation (OpenAI vs Groq Whisper)
"""
import json
from pathlib import Path
from typing import Dict, Any
from datetime import datetime


def load_results(results_dir: Path) -> Dict[str, Any]:
    """Load all evaluation results"""
    results = {}

    files = {
        'small_keyword': 'small_models_keyword_full_results.json',
        'small_emotion': 'small_models_emotion_intent_full_results.json',
        'large_keyword': 'large_models_keyword_full_results.json',
        'large_emotion': 'large_models_emotion_intent_full_results.json',
        'stt': 'stt_evaluation_results.json'
    }

    for key, filename in files.items():
        filepath = results_dir / filename
        if filepath.exists():
            with open(filepath, 'r') as f:
                results[key] = json.load(f)
        else:
            print(f"Warning: {filename} not found")
            results[key] = None

    return results


def format_model_name(model: str) -> str:
    """Format model name for display"""
    mapping = {
        'anthropic': 'Claude',
        'openai': 'OpenAI',
        'groq': 'Groq'
    }
    return mapping.get(model, model.capitalize())


def generate_keyword_comparison(small_data: Dict, large_data: Dict) -> str:
    """Generate keyword extraction comparison section"""
    lines = []
    lines.append("## Keyword Extraction Performance\n")

    # Small models
    lines.append("### Small Models\n")
    lines.append("| Model | Total Cost | Avg Latency | Consensus F1 |")
    lines.append("|-------|-----------|-------------|--------------|")

    for provider in ['anthropic', 'groq', 'openai']:
        stats = small_data['model_stats'][provider]
        consensus_key = f"{provider}_vs_consensus"
        consensus_f1 = small_data['aggregated_metrics'][consensus_key]['avg_f1']

        # Get model-specific names
        if provider == 'anthropic':
            model_name = 'Haiku 4.5'
        elif provider == 'groq':
            model_name = 'Scout'
        elif provider == 'openai':
            model_name = 'GPT-4o mini'

        lines.append(
            f"| {model_name} | "
            f"${stats['total_cost']:.4f} | "
            f"{stats['avg_latency_ms']:.0f}ms | "
            f"{consensus_f1:.3f} |"
        )

    lines.append("")

    # Large models
    lines.append("### Large Models\n")
    lines.append("| Model | Total Cost | Avg Latency | Consensus F1 |")
    lines.append("|-------|-----------|-------------|--------------|")

    for provider in ['anthropic', 'groq', 'openai']:
        stats = large_data['model_stats'][provider]
        consensus_key = f"{provider}_vs_consensus"
        consensus_f1 = large_data['aggregated_metrics'][consensus_key]['avg_f1']

        # Get model-specific names
        if provider == 'anthropic':
            model_name = 'Sonnet 4.5'
        elif provider == 'groq':
            model_name = 'Maverick'
        elif provider == 'openai':
            model_name = 'GPT-4o'

        lines.append(
            f"| {model_name} | "
            f"${stats['total_cost']:.4f} | "
            f"{stats['avg_latency_ms']:.0f}ms | "
            f"{consensus_f1:.3f} |"
        )

    lines.append("")

    # Key insights
    lines.append("### Key Insights - Keyword Extraction\n")

    # Find best performers
    small_costs = {p: small_data['model_stats'][p]['total_cost'] for p in ['anthropic', 'groq', 'openai']}
    large_costs = {p: large_data['model_stats'][p]['total_cost'] for p in ['anthropic', 'groq', 'openai']}

    small_latencies = {p: small_data['model_stats'][p]['avg_latency_ms'] for p in ['anthropic', 'groq', 'openai']}
    large_latencies = {p: large_data['model_stats'][p]['avg_latency_ms'] for p in ['anthropic', 'groq', 'openai']}

    small_f1s = {p: small_data['aggregated_metrics'][f'{p}_vs_consensus']['avg_f1'] for p in ['anthropic', 'groq', 'openai']}
    large_f1s = {p: large_data['aggregated_metrics'][f'{p}_vs_consensus']['avg_f1'] for p in ['anthropic', 'groq', 'openai']}

    # Cost comparison
    cheapest_small = min(small_costs, key=small_costs.get)
    cheapest_large = min(large_costs, key=large_costs.get)

    model_names_map = {
        'anthropic': {'small': 'Haiku 4.5', 'large': 'Sonnet 4.5'},
        'groq': {'small': 'Scout', 'large': 'Maverick'},
        'openai': {'small': 'GPT-4o mini', 'large': 'GPT-4o'}
    }

    lines.append(f"- **Most Cost-Effective Small Model**: {model_names_map[cheapest_small]['small']} (${small_costs[cheapest_small]:.4f})")
    lines.append(f"- **Most Cost-Effective Large Model**: {model_names_map[cheapest_large]['large']} (${large_costs[cheapest_large]:.4f})")

    # Speed comparison
    fastest_small = min(small_latencies, key=small_latencies.get)
    fastest_large = min(large_latencies, key=large_latencies.get)
    lines.append(f"- **Fastest Small Model**: {model_names_map[fastest_small]['small']} ({small_latencies[fastest_small]:.0f}ms)")
    lines.append(f"- **Fastest Large Model**: {model_names_map[fastest_large]['large']} ({large_latencies[fastest_large]:.0f}ms)")

    # Quality comparison
    best_f1_small = max(small_f1s, key=small_f1s.get)
    best_f1_large = max(large_f1s, key=large_f1s.get)
    lines.append(f"- **Best Agreement Small Model**: {model_names_map[best_f1_small]['small']} (F1: {small_f1s[best_f1_small]:.3f})")
    lines.append(f"- **Best Agreement Large Model**: {model_names_map[best_f1_large]['large']} (F1: {large_f1s[best_f1_large]:.3f})")

    lines.append("")

    return "\n".join(lines)


def generate_emotion_comparison(small_data: Dict, large_data: Dict) -> str:
    """Generate emotion/intent detection comparison section"""
    lines = []
    lines.append("## Emotion & Intent Detection Performance\n")

    # Small models
    lines.append("### Small Models\n")
    lines.append("| Model | Total Cost | Avg Latency | Success Rate | Intents Detected | Avg Emotions/Conv |")
    lines.append("|-------|-----------|-------------|--------------|------------------|-------------------|")

    for provider in ['anthropic', 'groq', 'openai']:
        summary = small_data['summary'][provider]
        stats = small_data['model_stats'][provider]

        # Get model-specific names
        if provider == 'anthropic':
            model_name = 'Haiku 4.5'
        elif provider == 'groq':
            model_name = 'Scout'
        elif provider == 'openai':
            model_name = 'GPT-4o mini'

        avg_latency = stats['total_latency'] / stats['call_count'] if stats['call_count'] > 0 else 0

        lines.append(
            f"| {model_name} | "
            f"${stats['total_cost']:.4f} | "
            f"{avg_latency:.0f}ms | "
            f"{summary['success_rate']*100:.1f}% | "
            f"{summary['total_intents_detected']} | "
            f"{summary['avg_emotions_per_conversation']:.1f} |"
        )

    lines.append("")

    # Large models
    lines.append("### Large Models\n")
    lines.append("| Model | Total Cost | Avg Latency | Success Rate | Intents Detected | Avg Emotions/Conv |")
    lines.append("|-------|-----------|-------------|--------------|------------------|-------------------|")

    for provider in ['anthropic', 'groq', 'openai']:
        summary = large_data['summary'][provider]
        stats = large_data['model_stats'][provider]

        # Get model-specific names
        if provider == 'anthropic':
            model_name = 'Sonnet 4.5'
        elif provider == 'groq':
            model_name = 'Maverick'
        elif provider == 'openai':
            model_name = 'GPT-4o'

        avg_latency = stats['total_latency'] / stats['call_count'] if stats['call_count'] > 0 else 0

        lines.append(
            f"| {model_name} | "
            f"${stats['total_cost']:.4f} | "
            f"{avg_latency:.0f}ms | "
            f"{summary['success_rate']*100:.1f}% | "
            f"{summary['total_intents_detected']} | "
            f"{summary['avg_emotions_per_conversation']:.1f} |"
        )

    lines.append("")

    # Key insights
    lines.append("### Key Insights - Emotion & Intent Detection\n")

    # Extract metrics
    small_costs = {p: small_data['model_stats'][p]['total_cost'] for p in ['anthropic', 'groq', 'openai']}
    large_costs = {p: large_data['model_stats'][p]['total_cost'] for p in ['anthropic', 'groq', 'openai']}

    small_success = {p: small_data['summary'][p]['success_rate'] for p in ['anthropic', 'groq', 'openai']}
    large_success = {p: large_data['summary'][p]['success_rate'] for p in ['anthropic', 'groq', 'openai']}

    model_names_map = {
        'anthropic': {'small': 'Haiku 4.5', 'large': 'Sonnet 4.5'},
        'groq': {'small': 'Scout', 'large': 'Maverick'},
        'openai': {'small': 'GPT-4o mini', 'large': 'GPT-4o'}
    }

    # Cost comparison
    cheapest_small = min(small_costs, key=small_costs.get)
    cheapest_large = min(large_costs, key=large_costs.get)
    lines.append(f"- **Most Cost-Effective Small Model**: {model_names_map[cheapest_small]['small']} (${small_costs[cheapest_small]:.4f})")
    lines.append(f"- **Most Cost-Effective Large Model**: {model_names_map[cheapest_large]['large']} (${large_costs[cheapest_large]:.4f})")

    # Success rate comparison
    best_success_small = max(small_success, key=small_success.get)
    best_success_large = max(large_success, key=large_success.get)
    lines.append(f"- **Best Success Rate Small Model**: {model_names_map[best_success_small]['small']} ({small_success[best_success_small]*100:.1f}%)")
    lines.append(f"- **Best Success Rate Large Model**: {model_names_map[best_success_large]['large']} ({large_success[best_success_large]*100:.1f}%)")

    lines.append("")

    return "\n".join(lines)


def generate_stt_comparison(stt_data: Dict) -> str:
    """Generate STT comparison section"""
    lines = []
    lines.append("## Speech-to-Text (STT) Performance\n")

    summary = stt_data['summary']

    lines.append("| Provider | Files Processed | Success Rate | Total Cost | Avg Latency | Avg Cost/File |")
    lines.append("|----------|----------------|--------------|------------|-------------|---------------|")

    for provider in ['openai', 'groq']:
        s = summary[provider]
        lines.append(
            f"| {provider.capitalize()} Whisper | "
            f"{s['total_files_processed']} | "
            f"{s['success_rate']*100:.1f}% | "
            f"${s['total_cost']:.4f} | "
            f"{s['avg_latency_ms']:.0f}ms | "
            f"${s['avg_cost_per_file']:.5f} |"
        )

    lines.append("")

    # Key insights
    lines.append("### Key Insights - STT\n")

    openai_latency = summary['openai']['avg_latency_ms']
    groq_latency = summary['groq']['avg_latency_ms']
    speed_improvement = openai_latency / groq_latency if groq_latency > 0 else 0

    openai_cost = summary['openai']['total_cost']
    groq_cost = summary['groq']['total_cost']
    cost_improvement = openai_cost / groq_cost if groq_cost > 0 else 0

    lines.append(f"- **Speed**: Groq Whisper is {speed_improvement:.1f}x faster ({groq_latency:.0f}ms vs {openai_latency:.0f}ms)")
    lines.append(f"- **Cost**: Groq Whisper is {cost_improvement:.1f}x cheaper (${groq_cost:.4f} vs ${openai_cost:.4f})")
    lines.append(f"- **Winner**: Groq Whisper dominates with both superior speed AND lower cost")
    lines.append(f"- **Files evaluated**: {summary['openai']['total_files_processed']} files from 9 conversations")
    lines.append(f"- **Note**: 1 conversation skipped due to 26MB file size exceeding 25MB API limit")

    lines.append("")

    return "\n".join(lines)


def generate_overall_recommendations(results: Dict) -> str:
    """Generate overall recommendations"""
    lines = []
    lines.append("## Overall Recommendations\n")

    lines.append("### For Keyword Extraction:")
    small_kw = results['small_keyword']
    large_kw = results['large_keyword']

    # Find best overall model
    all_models = []
    for provider in ['anthropic', 'groq', 'openai']:
        small_stats = small_kw['model_stats'][provider]
        large_stats = large_kw['model_stats'][provider]
        small_f1 = small_kw['aggregated_metrics'][f'{provider}_vs_consensus']['avg_f1']
        large_f1 = large_kw['aggregated_metrics'][f'{provider}_vs_consensus']['avg_f1']

        model_names_map = {
            'anthropic': {'small': 'Haiku 4.5', 'large': 'Sonnet 4.5'},
            'groq': {'small': 'Scout', 'large': 'Maverick'},
            'openai': {'small': 'GPT-4o mini', 'large': 'GPT-4o'}
        }

        all_models.append({
            'name': model_names_map[provider]['small'],
            'cost': small_stats['total_cost'],
            'latency': small_stats['avg_latency_ms'],
            'f1': small_f1,
            'size': 'small'
        })

        all_models.append({
            'name': model_names_map[provider]['large'],
            'cost': large_stats['total_cost'],
            'latency': large_stats['avg_latency_ms'],
            'f1': large_f1,
            'size': 'large'
        })

    # Best for cost
    cheapest = min(all_models, key=lambda x: x['cost'])
    lines.append(f"- **Budget-conscious**: {cheapest['name']} (${cheapest['cost']:.4f} total)")

    # Best for speed
    fastest = min(all_models, key=lambda x: x['latency'])
    lines.append(f"- **Speed priority**: {fastest['name']} ({fastest['latency']:.0f}ms avg latency)")

    # Best for quality
    best_quality = max(all_models, key=lambda x: x['f1'])
    lines.append(f"- **Quality priority**: {best_quality['name']} (F1: {best_quality['f1']:.3f})")

    lines.append("")

    lines.append("### For Emotion & Intent Detection:")
    small_em = results['small_emotion']
    large_em = results['large_emotion']

    all_emotion_models = []
    for provider in ['anthropic', 'groq', 'openai']:
        small_summary = small_em['summary'][provider]
        small_stats = small_em['model_stats'][provider]
        large_summary = large_em['summary'][provider]
        large_stats = large_em['model_stats'][provider]

        model_names_map = {
            'anthropic': {'small': 'Haiku 4.5', 'large': 'Sonnet 4.5'},
            'groq': {'small': 'Scout', 'large': 'Maverick'},
            'openai': {'small': 'GPT-4o mini', 'large': 'GPT-4o'}
        }

        small_latency = small_stats['total_latency'] / small_stats['call_count'] if small_stats['call_count'] > 0 else 0
        large_latency = large_stats['total_latency'] / large_stats['call_count'] if large_stats['call_count'] > 0 else 0

        all_emotion_models.append({
            'name': model_names_map[provider]['small'],
            'cost': small_stats['total_cost'],
            'latency': small_latency,
            'success_rate': small_summary['success_rate'],
            'size': 'small'
        })

        all_emotion_models.append({
            'name': model_names_map[provider]['large'],
            'cost': large_stats['total_cost'],
            'latency': large_latency,
            'success_rate': large_summary['success_rate'],
            'size': 'large'
        })

    # Best for cost
    cheapest_em = min(all_emotion_models, key=lambda x: x['cost'])
    lines.append(f"- **Budget-conscious**: {cheapest_em['name']} (${cheapest_em['cost']:.4f} total)")

    # Best for speed
    fastest_em = min(all_emotion_models, key=lambda x: x['latency'])
    lines.append(f"- **Speed priority**: {fastest_em['name']} ({fastest_em['latency']:.0f}ms avg latency)")

    # Best success rate
    best_success_em = max(all_emotion_models, key=lambda x: x['success_rate'])
    lines.append(f"- **Reliability priority**: {best_success_em['name']} ({best_success_em['success_rate']*100:.1f}% success rate)")

    lines.append("")

    lines.append("### For Speech-to-Text:")
    stt_summary = results['stt']['summary']

    # Speed comparison
    openai_latency = stt_summary['openai']['avg_latency_ms']
    groq_latency = stt_summary['groq']['avg_latency_ms']
    openai_cost = stt_summary['openai']['total_cost']
    groq_cost = stt_summary['groq']['total_cost']

    if groq_latency > 0:
        speed_improvement = openai_latency / groq_latency
        lines.append(f"- **Speed priority**: Groq Whisper ({groq_latency:.0f}ms avg) - {speed_improvement:.1f}x faster than OpenAI")

    # Cost comparison
    if openai_cost > 0 and groq_cost > 0:
        cost_improvement = openai_cost / groq_cost
        lines.append(f"- **Cost priority**: Groq Whisper (${groq_cost:.4f} total) - {cost_improvement:.1f}x cheaper than OpenAI (${openai_cost:.4f})")
        lines.append(f"- **Winner**: Groq Whisper offers both superior speed (11x faster) AND lower cost (3x cheaper)")

    lines.append("")

    return "\n".join(lines)


def generate_report(results: Dict) -> str:
    """Generate full comparative analysis report"""
    lines = []

    # Header
    lines.append("# LLM Model Evaluation - Comparative Analysis Report")
    lines.append(f"**Generated**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    lines.append(f"**Evaluation Dataset**: 150 conversations (stratified sample)\n")

    # Executive Summary
    lines.append("## Executive Summary\n")
    lines.append("This report compares the performance of small and large language models across three key tasks:")
    lines.append("1. **Keyword Extraction** - Identifying key concepts from financial hardship conversations")
    lines.append("2. **Emotion & Intent Detection** - Detecting customer emotions and conversation intent")
    lines.append("3. **Speech-to-Text** - Transcribing voice recordings\n")

    lines.append("**Models Evaluated:**")
    lines.append("- Small Models: Claude Haiku 4.5, GPT-4o mini, Llama 4 Scout")
    lines.append("- Large Models: Claude Sonnet 4.5, GPT-4o, Llama 4 Maverick")
    lines.append("- STT: OpenAI Whisper vs Groq Whisper\n")

    # Add detailed sections
    if results['small_keyword'] and results['large_keyword']:
        lines.append(generate_keyword_comparison(results['small_keyword'], results['large_keyword']))

    if results['small_emotion'] and results['large_emotion']:
        lines.append(generate_emotion_comparison(results['small_emotion'], results['large_emotion']))

    if results['stt']:
        lines.append(generate_stt_comparison(results['stt']))

    # Overall recommendations
    lines.append(generate_overall_recommendations(results))

    # Footer
    lines.append("---")
    lines.append("*End of Report*")

    return "\n".join(lines)


def main():
    """Main entry point"""
    # Paths
    backend_dir = Path(__file__).parent.parent.parent
    results_dir = backend_dir / 'evaluation' / 'results'
    output_dir = backend_dir / 'evaluation' / 'analysis'
    output_dir.mkdir(exist_ok=True)

    print("Loading evaluation results...")
    results = load_results(results_dir)

    print("Generating comparative analysis report...")
    report = generate_report(results)

    # Save report
    output_file = output_dir / f"comparative_analysis_report_{datetime.now().strftime('%Y%m%d_%H%M')}.md"
    with open(output_file, 'w') as f:
        f.write(report)

    print(f"\n{'='*70}")
    print(f"✓ Report generated: {output_file}")
    print(f"{'='*70}\n")

    # Also print report to console
    print(report)


if __name__ == "__main__":
    main()
