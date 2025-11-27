"""
Metrics calculation for inter-model keyword extraction evaluation
"""
from typing import Dict, List, Set, Any, Tuple
import numpy as np


def flatten_keywords(keyword_dict: Dict[str, List[str]]) -> Set[str]:
    """Flatten categorized keywords into a single set"""
    all_keywords = []
    for category_keywords in keyword_dict.values():
        if isinstance(category_keywords, list):
            all_keywords.extend(category_keywords)
    return set(k.lower().strip() for k in all_keywords)


def jaccard_similarity(set1: Set[str], set2: Set[str]) -> float:
    """Calculate Jaccard similarity between two keyword sets"""
    if not set1 and not set2:
        return 1.0
    if not set1 or not set2:
        return 0.0

    intersection = len(set1 & set2)
    union = len(set1 | set2)

    return intersection / union if union > 0 else 0.0


def precision_recall_f1(predicted: Set[str], gold: Set[str]) -> Tuple[float, float, float]:
    """
    Calculate precision, recall, and F1 score

    Args:
        predicted: Predicted keywords set
        gold: Gold standard keywords set

    Returns:
        (precision, recall, f1_score)
    """
    if not predicted and not gold:
        return 1.0, 1.0, 1.0

    if not predicted:
        return 0.0, 0.0, 0.0

    if not gold:
        return 0.0, 0.0, 0.0

    true_positives = len(predicted & gold)
    precision = true_positives / len(predicted) if len(predicted) > 0 else 0.0
    recall = true_positives / len(gold) if len(gold) > 0 else 0.0

    if precision + recall == 0:
        f1 = 0.0
    else:
        f1 = 2 * (precision * recall) / (precision + recall)

    return precision, recall, f1


def calculate_pairwise_agreement(
    results: Dict[str, Dict[str, Any]]
) -> Dict[str, Dict[str, float]]:
    """
    Calculate pairwise agreement between models

    Args:
        results: Dict mapping model name to {keywords: dict, ...}

    Returns:
        Dict of pairwise metrics
    """
    model_names = list(results.keys())
    pairwise_metrics = {}

    for i, model1 in enumerate(model_names):
        for model2 in model_names[i+1:]:
            pair_name = f"{model1}_vs_{model2}"

            set1 = flatten_keywords(results[model1]['keywords'])
            set2 = flatten_keywords(results[model2]['keywords'])

            jaccard = jaccard_similarity(set1, set2)
            precision, recall, f1 = precision_recall_f1(set1, set2)

            pairwise_metrics[pair_name] = {
                'jaccard': jaccard,
                'f1': f1,
                'precision': precision,
                'recall': recall,
                'overlap_count': len(set1 & set2),
                'model1_count': len(set1),
                'model2_count': len(set2),
                'union_count': len(set1 | set2),
            }

    return pairwise_metrics


def build_consensus(
    results: Dict[str, Dict[str, Any]],
    threshold: int = 2
) -> Dict[str, List[str]]:
    """
    Build consensus keywords appearing in at least threshold models

    Args:
        results: Dict mapping model name to {keywords: dict, ...}
        threshold: Minimum number of models that must agree (default: 2)

    Returns:
        Dict with consensus keywords by category
    """
    # Collect all keywords with counts
    keyword_counts = {}  # keyword -> count

    for model_name, result in results.items():
        keywords_flat = flatten_keywords(result['keywords'])
        for kw in keywords_flat:
            keyword_counts[kw] = keyword_counts.get(kw, 0) + 1

    # Filter by threshold
    consensus_keywords = {
        kw: count for kw, count in keyword_counts.items()
        if count >= threshold
    }

    # Categorize consensus keywords
    # For now, return as flat list. Can categorize later if needed.
    return {
        'all': list(consensus_keywords.keys()),
        'strong_consensus': [kw for kw, count in consensus_keywords.items() if count == len(results)],
        'moderate_consensus': [kw for kw, count in consensus_keywords.items() if count == threshold and count < len(results)],
        'keyword_counts': consensus_keywords,
    }


def calculate_model_vs_consensus(
    model_keywords: Dict[str, List[str]],
    consensus: Dict[str, List[str]]
) -> Dict[str, float]:
    """
    Calculate metrics for a single model against consensus

    Args:
        model_keywords: Keywords extracted by the model
        consensus: Consensus keywords

    Returns:
        Dict of metrics
    """
    model_set = flatten_keywords(model_keywords)
    consensus_set = set(consensus['all'])

    precision, recall, f1 = precision_recall_f1(model_set, consensus_set)

    unique_keywords = model_set - consensus_set

    return {
        'precision': precision,
        'recall': recall,
        'f1': f1,
        'total_keywords': len(model_set),
        'consensus_keywords': len(consensus_set),
        'unique_keywords': len(unique_keywords),
        'unique_keyword_list': list(unique_keywords),
    }


def aggregate_conversation_metrics(
    conversation_results: List[Dict[str, Any]]
) -> Dict[str, Dict[str, float]]:
    """
    Aggregate metrics across multiple conversations

    Args:
        conversation_results: List of per-conversation results

    Returns:
        Aggregated metrics per model
    """
    # Collect metrics by model
    model_metrics = {}

    for conv_result in conversation_results:
        # Pairwise agreements
        if 'pairwise_agreement' in conv_result:
            for pair_name, metrics in conv_result['pairwise_agreement'].items():
                if pair_name not in model_metrics:
                    model_metrics[pair_name] = []
                model_metrics[pair_name].append(metrics)

        # Model vs consensus
        if 'model_vs_consensus' in conv_result:
            for model_name, metrics in conv_result['model_vs_consensus'].items():
                key = f"{model_name}_vs_consensus"
                if key not in model_metrics:
                    model_metrics[key] = []
                model_metrics[key].append(metrics)

    # Calculate averages
    aggregated = {}
    for key, metrics_list in model_metrics.items():
        aggregated[key] = {}

        # Average numeric metrics
        numeric_keys = ['jaccard', 'f1', 'precision', 'recall',
                       'overlap_count', 'total_keywords', 'unique_keywords']

        for metric_key in numeric_keys:
            values = [m[metric_key] for m in metrics_list if metric_key in m]
            if values:
                aggregated[key][f'avg_{metric_key}'] = np.mean(values)
                aggregated[key][f'std_{metric_key}'] = np.std(values)
                aggregated[key][f'min_{metric_key}'] = np.min(values)
                aggregated[key][f'max_{metric_key}'] = np.max(values)

    return aggregated


def calculate_category_agreement(
    results: Dict[str, Dict[str, Any]],
    category: str
) -> Dict[str, float]:
    """
    Calculate agreement for a specific keyword category

    Args:
        results: Dict mapping model name to {keywords: dict, ...}
        category: Category name (e.g., 'financial_distress')

    Returns:
        Category-specific agreement metrics
    """
    category_keywords = {}

    for model_name, result in results.items():
        if category in result['keywords']:
            kw_set = set(k.lower().strip() for k in result['keywords'][category])
            category_keywords[model_name] = kw_set
        else:
            category_keywords[model_name] = set()

    if len(category_keywords) < 2:
        return {}

    # Calculate pairwise agreement for this category
    model_names = list(category_keywords.keys())
    agreements = []

    for i, model1 in enumerate(model_names):
        for model2 in model_names[i+1:]:
            set1 = category_keywords[model1]
            set2 = category_keywords[model2]
            jaccard = jaccard_similarity(set1, set2)
            agreements.append(jaccard)

    return {
        'category': category,
        'avg_jaccard': np.mean(agreements) if agreements else 0.0,
        'min_jaccard': np.min(agreements) if agreements else 0.0,
        'max_jaccard': np.max(agreements) if agreements else 0.0,
    }


if __name__ == "__main__":
    # Test metrics calculation
    print("Testing metrics calculation...")

    # Mock results
    mock_results = {
        'anthropic': {
            'keywords': {
                'financial_distress': ['struggling', 'job loss', "can't pay"],
                'crisis_risk': ['urgent', 'worried'],
            }
        },
        'openai': {
            'keywords': {
                'financial_distress': ['struggling', 'unemployment', "can't afford"],
                'crisis_risk': ['urgent', 'emergency'],
            }
        },
        'groq': {
            'keywords': {
                'financial_distress': ['struggling', 'job loss', 'debt'],
                'crisis_risk': ['worried', 'stressed'],
            }
        }
    }

    # Test pairwise agreement
    pairwise = calculate_pairwise_agreement(mock_results)
    print("\nPairwise Agreement:")
    for pair, metrics in pairwise.items():
        print(f"  {pair}: Jaccard={metrics['jaccard']:.3f}, F1={metrics['f1']:.3f}")

    # Test consensus
    consensus = build_consensus(mock_results, threshold=2)
    print(f"\nConsensus (≥2 models): {consensus['all']}")
    print(f"Strong consensus (3/3): {consensus['strong_consensus']}")

    # Test model vs consensus
    for model_name in mock_results.keys():
        metrics = calculate_model_vs_consensus(mock_results[model_name]['keywords'], consensus)
        print(f"\n{model_name} vs consensus:")
        print(f"  F1: {metrics['f1']:.3f}, Unique: {metrics['unique_keywords']}")
