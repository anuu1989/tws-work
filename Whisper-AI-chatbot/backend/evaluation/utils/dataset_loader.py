"""
Dataset loader for TW Financial Hardship Batch conversations
"""
import json
import random
from pathlib import Path
from typing import List, Dict, Any


class DatasetLoader:
    """Load and sample conversations from TW Financial Hardship Batch dataset"""

    def __init__(self, dataset_path: str = None):
        if dataset_path is None:
            # Default to tests directory (in backend/tests not evaluation/tests)
            current_dir = Path(__file__).parent.parent.parent
            dataset_path = current_dir / "tests" / "TW Financial Hardship Batch.json"

        self.dataset_path = Path(dataset_path)
        self.conversations = []

    def load(self) -> List[Dict[str, Any]]:
        """Load all conversations from dataset"""
        with open(self.dataset_path, 'r', encoding='utf-8') as f:
            self.conversations = json.load(f)
        return self.conversations

    def sample(self, n: int, seed: int = 42) -> List[Dict[str, Any]]:
        """Sample n conversations randomly"""
        if not self.conversations:
            self.load()

        random.seed(seed)
        return random.sample(self.conversations, min(n, len(self.conversations)))

    def get_by_ids(self, conversation_ids: List[str]) -> List[Dict[str, Any]]:
        """Get specific conversations by ID"""
        if not self.conversations:
            self.load()

        return [
            conv for conv in self.conversations
            if conv.get('id') in conversation_ids
        ]

    def get_stratified_sample(
        self,
        n: int,
        by: str = 'length',
        seed: int = 42
    ) -> List[Dict[str, Any]]:
        """
        Get stratified sample based on conversation characteristics

        Args:
            n: Number of conversations to sample
            by: Stratification method ('length', 'turns', 'random')
            seed: Random seed for reproducibility
        """
        if not self.conversations:
            self.load()

        random.seed(seed)

        if by == 'random':
            return self.sample(n, seed)

        # Stratify by conversation length
        if by == 'length':
            # Calculate total characters
            conv_with_length = [
                (conv, sum(len(turn['content']) for turn in conv['conversation']))
                for conv in self.conversations
            ]
            conv_with_length.sort(key=lambda x: x[1])

        elif by == 'turns':
            # Stratify by number of turns
            conv_with_length = [
                (conv, len(conv['conversation']))
                for conv in self.conversations
            ]
            conv_with_length.sort(key=lambda x: x[1])

        else:
            raise ValueError(f"Unknown stratification method: {by}")

        # Divide into thirds and sample evenly
        total = len(conv_with_length)
        third = total // 3
        sample_per_third = n // 3
        remainder = n % 3

        short = [c[0] for c in conv_with_length[:third]]
        medium = [c[0] for c in conv_with_length[third:2*third]]
        long = [c[0] for c in conv_with_length[2*third:]]

        sample = (
            random.sample(short, min(sample_per_third, len(short))) +
            random.sample(medium, min(sample_per_third, len(medium))) +
            random.sample(long, min(sample_per_third + remainder, len(long)))
        )

        return sample

    def get_conversation_stats(self) -> Dict[str, Any]:
        """Get statistics about the dataset"""
        if not self.conversations:
            self.load()

        turn_counts = [len(conv['conversation']) for conv in self.conversations]
        char_counts = [
            sum(len(turn['content']) for turn in conv['conversation'])
            for conv in self.conversations
        ]

        return {
            'total_conversations': len(self.conversations),
            'avg_turns': sum(turn_counts) / len(turn_counts),
            'min_turns': min(turn_counts),
            'max_turns': max(turn_counts),
            'avg_characters': sum(char_counts) / len(char_counts),
            'min_characters': min(char_counts),
            'max_characters': max(char_counts),
        }


if __name__ == "__main__":
    # Test the loader
    loader = DatasetLoader()
    loader.load()

    stats = loader.get_conversation_stats()
    print("Dataset Statistics:")
    print(f"  Total conversations: {stats['total_conversations']}")
    print(f"  Avg turns: {stats['avg_turns']:.1f}")
    print(f"  Avg characters: {stats['avg_characters']:.0f}")
    print()

    # Test sampling
    sample = loader.sample(5)
    print(f"Sampled {len(sample)} conversations")
    for conv in sample[:2]:
        print(f"  - {conv['id'][:8]}... ({len(conv['conversation'])} turns)")
