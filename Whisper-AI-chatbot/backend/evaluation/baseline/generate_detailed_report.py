"""
Generate detailed evaluation report from results
"""
import json
import sys
from pathlib import Path
from typing import Dict, Any
import numpy as np

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))


def load_results(phase: str) -> Dict[str, Any]:
    """Load results from JSON file"""
    results_path = Path(__file__).parent.parent / 'results' / f'{phase}_results.json'
    with open(results_path, 'r') as f:
        return json.load(f)


def print_header(title: str, level: int = 1):
    """Print formatted header"""
    if level == 1:
        print(f"\n{'='*70}")
        print(f"{title.center(70)}")
        print(f"{'='*70}")
    elif level == 2:
        print(f"\n{'-'*70}")
        print(f"{title}")
        print(f"{'-'*70}")
    else:
        print(f"\n{title}")
        print(f"{'·'*50}")


def print_executive_summary(data: Dict[str, Any]):
    """Print executive summary dashboard"""
    print_header("EXECUTIVE SUMMARY", 1)

    num_convs = len(data['conversations'])
    models = list(data['model_stats'].keys())

    print(f"\n📊 Evaluation Overview:")
    print(f"   • Conversations Evaluated: {num_convs}")
    print(f"   • Models Compared: {', '.join([m.upper() for m in models])}")
    print(f"   • Timestamp: {data['metadata']['timestamp']}")

    print_header("Model Comparison Dashboard", 2)

    # Create comparison table
    print(f"\n{'Metric':<25} {'Groq':<12} {'OpenAI':<12} {'Anthropic':<12}")
    print(f"{'-'*70}")

    # Cost
    costs = {m: data['model_stats'][m]['avg_cost'] for m in models}
    print(f"{'💰 Cost/Conversation':<25} ", end='')
    for model in ['groq', 'openai', 'anthropic']:
        if model in costs:
            print(f"${costs[model]:.6f}".ljust(12), end=' ')
    print()

    # Total cost
    total_costs = {m: data['model_stats'][m]['total_cost'] for m in models}
    print(f"{'💵 Total Cost':<25} ", end='')
    for model in ['groq', 'openai', 'anthropic']:
        if model in total_costs:
            print(f"${total_costs[model]:.4f}".ljust(12), end=' ')
    print()

    # Latency
    latencies = {m: data['model_stats'][m]['avg_latency_ms'] for m in models}
    print(f"{'⚡ Avg Latency':<25} ", end='')
    for model in ['groq', 'openai', 'anthropic']:
        if model in latencies:
            print(f"{latencies[model]:.0f}ms".ljust(12), end=' ')
    print()

    # F1 Score
    print(f"{'📈 F1 vs Consensus':<25} ", end='')
    for model in ['groq', 'openai', 'anthropic']:
        key = f"{model}_vs_consensus"
        if key in data['aggregated_metrics'] and 'avg_f1' in data['aggregated_metrics'][key]:
            f1 = data['aggregated_metrics'][key]['avg_f1']
            print(f"{f1:.3f}".ljust(12), end=' ')
        else:
            print("N/A".ljust(12), end=' ')
    print()

    # Precision
    print(f"{'🎯 Precision':<25} ", end='')
    for model in ['groq', 'openai', 'anthropic']:
        key = f"{model}_vs_consensus"
        if key in data['aggregated_metrics'] and 'avg_precision' in data['aggregated_metrics'][key]:
            prec = data['aggregated_metrics'][key]['avg_precision']
            print(f"{prec:.3f}".ljust(12), end=' ')
        else:
            print("N/A".ljust(12), end=' ')
    print()

    # Recall
    print(f"{'🔍 Recall':<25} ", end='')
    for model in ['groq', 'openai', 'anthropic']:
        key = f"{model}_vs_consensus"
        if key in data['aggregated_metrics'] and 'avg_recall' in data['aggregated_metrics'][key]:
            recall = data['aggregated_metrics'][key]['avg_recall']
            print(f"{recall:.3f}".ljust(12), end=' ')
        else:
            print("N/A".ljust(12), end=' ')
    print()

    # Unique keywords
    print(f"{'🌟 Avg Unique Keywords':<25} ", end='')
    for model in ['groq', 'openai', 'anthropic']:
        key = f"{model}_vs_consensus"
        if key in data['aggregated_metrics'] and 'avg_unique_keywords' in data['aggregated_metrics'][key]:
            unique = data['aggregated_metrics'][key]['avg_unique_keywords']
            print(f"{unique:.1f}".ljust(12), end=' ')
        else:
            print("N/A".ljust(12), end=' ')
    print()

    print(f"{'-'*70}")


def print_quality_analysis(data: Dict[str, Any]):
    """Print detailed quality analysis"""
    print_header("QUALITY ANALYSIS", 1)

    for model in ['anthropic', 'openai', 'groq']:
        key = f"{model}_vs_consensus"
        if key not in data['aggregated_metrics']:
            continue

        metrics = data['aggregated_metrics'][key]
        if 'avg_f1' not in metrics:
            continue

        print_header(f"{model.upper()} Performance", 2)

        print(f"\n📊 Overall Metrics:")
        print(f"   • F1 Score:    {metrics['avg_f1']:.3f} (±{metrics.get('std_f1', 0):.3f})")
        print(f"   • Precision:   {metrics['avg_precision']:.3f} (±{metrics.get('std_precision', 0):.3f})")
        print(f"   • Recall:      {metrics['avg_recall']:.3f} (±{metrics.get('std_recall', 0):.3f})")

        print(f"\n🎯 Extraction Characteristics:")
        print(f"   • Avg Keywords Extracted: {metrics.get('avg_total_keywords', 0):.1f}")
        print(f"   • Avg Unique Keywords:    {metrics.get('avg_unique_keywords', 0):.1f}")

        # Performance distribution
        if 'min_f1' in metrics and 'max_f1' in metrics:
            print(f"\n📈 Performance Range:")
            print(f"   • Best F1:  {metrics['max_f1']:.3f}")
            print(f"   • Worst F1: {metrics['min_f1']:.3f}")
            print(f"   • Range:    {metrics['max_f1'] - metrics['min_f1']:.3f}")

        # Interpretation
        print(f"\n💡 Interpretation:")
        f1 = metrics['avg_f1']
        prec = metrics['avg_precision']
        recall = metrics['avg_recall']

        if f1 >= 0.75:
            print(f"   ✓ Excellent overall quality")
        elif f1 >= 0.65:
            print(f"   ✓ Good overall quality")
        elif f1 >= 0.55:
            print(f"   ⚠ Moderate quality - room for improvement")
        else:
            print(f"   ✗ Low quality - significant improvements needed")

        if prec > recall:
            print(f"   • Conservative extraction (high precision, lower recall)")
            print(f"   • Tends to miss some keywords but rarely wrong")
        elif recall > prec:
            print(f"   • Comprehensive extraction (high recall, lower precision)")
            print(f"   • Catches most keywords but may over-extract")
        else:
            print(f"   • Balanced extraction approach")


def print_agreement_analysis(data: Dict[str, Any]):
    """Print inter-model agreement analysis"""
    print_header("INTER-MODEL AGREEMENT", 1)

    # Pairwise agreement
    print_header("Pairwise Agreement Scores", 2)

    pairs = []
    for key, metrics in data['aggregated_metrics'].items():
        if '_vs_' in key and 'consensus' not in key:
            if 'avg_jaccard' in metrics:
                pairs.append((key, metrics))

    if pairs:
        print(f"\n{'Model Pair':<30} {'Jaccard':<10} {'F1':<10} {'Agreement'}")
        print(f"{'-'*70}")

        for pair_name, metrics in sorted(pairs, key=lambda x: x[1]['avg_f1'], reverse=True):
            jaccard = metrics['avg_jaccard']
            f1 = metrics['avg_f1']

            # Agreement level
            if f1 >= 0.7:
                agreement = "🟢 High"
            elif f1 >= 0.5:
                agreement = "🟡 Moderate"
            else:
                agreement = "🔴 Low"

            print(f"{pair_name:<30} {jaccard:.3f}      {f1:.3f}      {agreement}")

        # Overall interpretation
        avg_agreement = np.mean([m['avg_f1'] for _, m in pairs])
        print(f"\n💡 Overall Agreement: {avg_agreement:.3f}")
        if avg_agreement >= 0.6:
            print(f"   ✓ Models show good agreement on keyword extraction")
        elif avg_agreement >= 0.4:
            print(f"   ⚠ Moderate agreement - models have different strategies")
        else:
            print(f"   ✗ Low agreement - significant model divergence")


def print_consensus_analysis(data: Dict[str, Any]):
    """Print consensus analysis"""
    print_header("CONSENSUS ANALYSIS", 1)

    # Analyze consensus strength across conversations
    strong_consensus = []
    moderate_consensus = []
    total_consensus = []

    for conv in data['conversations']:
        if 'consensus' in conv:
            strong_consensus.append(len(conv['consensus'].get('strong_consensus', [])))
            moderate_consensus.append(len(conv['consensus'].get('moderate_consensus', [])))
            total_consensus.append(len(conv['consensus'].get('all', [])))

    if total_consensus:
        print(f"\n📊 Consensus Statistics (across {len(data['conversations'])} conversations):")
        print(f"\n{'Consensus Type':<25} {'Avg':<8} {'Min':<8} {'Max':<8}")
        print(f"{'-'*70}")
        print(f"{'Strong (3/3 models)':<25} {np.mean(strong_consensus):.1f}    {min(strong_consensus):<8} {max(strong_consensus)}")
        print(f"{'Moderate (2/3 models)':<25} {np.mean(moderate_consensus):.1f}    {min(moderate_consensus):<8} {max(moderate_consensus)}")
        print(f"{'Total (≥2/3 models)':<25} {np.mean(total_consensus):.1f}    {min(total_consensus):<8} {max(total_consensus)}")

        # Consensus rate
        strong_rate = np.mean(strong_consensus) / np.mean(total_consensus) if np.mean(total_consensus) > 0 else 0
        print(f"\n💡 Strong Consensus Rate: {strong_rate:.1%}")
        if strong_rate >= 0.5:
            print(f"   ✓ High unanimity - models frequently agree on all keywords")
        elif strong_rate >= 0.3:
            print(f"   ⚠ Moderate unanimity - some divergence expected")
        else:
            print(f"   ⚠ Low unanimity - significant model differences")


def print_cost_performance_analysis(data: Dict[str, Any]):
    """Print cost-performance tradeoff analysis"""
    print_header("COST-PERFORMANCE ANALYSIS", 1)

    print(f"\n📊 Value Metrics:")
    print(f"\n{'Model':<15} {'F1/Dollar':<15} {'F1/Second':<15} {'Keywords/$':<15}")
    print(f"{'-'*70}")

    for model in ['groq', 'openai', 'anthropic']:
        key = f"{model}_vs_consensus"
        if key not in data['aggregated_metrics']:
            continue

        metrics = data['aggregated_metrics'][key]
        if 'avg_f1' not in metrics:
            continue

        model_stats = data['model_stats'][model]

        f1 = metrics['avg_f1']
        avg_cost = model_stats['avg_cost']
        avg_latency_sec = model_stats['avg_latency_ms'] / 1000
        avg_keywords = metrics.get('avg_total_keywords', 0)

        # Calculate value metrics
        f1_per_dollar = f1 / avg_cost if avg_cost > 0 else 0
        f1_per_second = f1 / avg_latency_sec if avg_latency_sec > 0 else 0
        keywords_per_dollar = avg_keywords / avg_cost if avg_cost > 0 else 0

        print(f"{model.upper():<15} {f1_per_dollar:<15.0f} {f1_per_second:<15.3f} {keywords_per_dollar:<15.0f}")

    print(f"\n💡 Interpretation:")
    print(f"   • F1/Dollar:   Quality per unit cost (higher is better)")
    print(f"   • F1/Second:   Quality per unit time (higher is better)")
    print(f"   • Keywords/$:  Keyword extraction efficiency (context-dependent)")


def print_recommendation(data: Dict[str, Any]):
    """Print model recommendation"""
    print_header("RECOMMENDATIONS", 1)

    # Collect scores
    scores = {}
    for model in ['groq', 'openai', 'anthropic']:
        key = f"{model}_vs_consensus"
        if key not in data['aggregated_metrics']:
            continue

        metrics = data['aggregated_metrics'][key]
        if 'avg_f1' not in metrics:
            continue

        model_stats = data['model_stats'][model]

        scores[model] = {
            'f1': metrics['avg_f1'],
            'cost': model_stats['avg_cost'],
            'latency': model_stats['avg_latency_ms'],
            'precision': metrics['avg_precision'],
            'recall': metrics['avg_recall']
        }

    if not scores:
        print("Insufficient data for recommendations")
        return

    # Find best in each category
    best_quality = max(scores.items(), key=lambda x: x[1]['f1'])
    best_cost = min(scores.items(), key=lambda x: x[1]['cost'])
    best_speed = min(scores.items(), key=lambda x: x[1]['latency'])

    # Calculate cost-performance score
    best_value = max(scores.items(), key=lambda x: x[1]['f1'] / x[1]['cost'] if x[1]['cost'] > 0 else 0)

    print(f"\n🏆 Best for Quality:        {best_quality[0].upper()}")
    print(f"   • F1 Score: {best_quality[1]['f1']:.3f}")
    print(f"   • Use when: Accuracy is paramount")

    print(f"\n💰 Best for Cost:           {best_cost[0].upper()}")
    print(f"   • Cost: ${best_cost[1]['cost']:.6f}/conversation")
    print(f"   • Use when: Budget constraints are primary concern")

    print(f"\n⚡ Best for Speed:          {best_speed[0].upper()}")
    print(f"   • Latency: {best_speed[1]['latency']:.0f}ms")
    print(f"   • Use when: Real-time response is critical")

    print(f"\n🎯 Best Cost-Performance:   {best_value[0].upper()}")
    print(f"   • Value Score: {best_value[1]['f1'] / best_value[1]['cost']:.0f} (F1/Dollar)")
    print(f"   • Use when: Need balance of quality and cost")

    print(f"\n📌 Overall Recommendation:")
    # Determine overall recommendation based on multiple factors
    if best_value[0] == best_quality[0]:
        print(f"   ✓ {best_value[0].upper()} - Best quality AND cost-performance")
    elif best_cost[1]['cost'] < best_quality[1]['cost'] * 0.1 and best_cost[1]['f1'] > 0.7:
        print(f"   ✓ {best_cost[0].upper()} - Dramatically cheaper with good quality")
    else:
        print(f"   ✓ {best_value[0].upper()} - Best overall value for production use")


def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(description='Generate detailed evaluation report')
    parser.add_argument('--phase', type=str, default='phase1', help='Phase name (default: phase1)')
    args = parser.parse_args()

    try:
        # Load results
        data = load_results(args.phase)

        # Generate report
        print_executive_summary(data)
        print_quality_analysis(data)
        print_agreement_analysis(data)
        print_consensus_analysis(data)
        print_cost_performance_analysis(data)
        print_recommendation(data)

        print("\n" + "="*70)
        print("Report generation complete!".center(70))
        print("="*70 + "\n")

    except FileNotFoundError:
        print(f"❌ Results file not found for {args.phase}")
        print(f"   Please ensure evaluation has completed and results exist.")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error generating report: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
