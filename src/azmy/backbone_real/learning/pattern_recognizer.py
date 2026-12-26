"""
Pattern Recognizer - متعرف الأنماط
يحلل تسلسلات الأحداث لاكتشاف الأنماط المتكررة (N-gram).
Zero external dependencies.
"""
from typing import List, Dict, Any, Tuple
from collections import Counter
from dataclasses import dataclass

@dataclass
class Pattern:
    sequence: Tuple[str, ...]
    frequency: int
    confidence: float

class PatternRecognizer:
    def __init__(self, n_gram_size: int = 3):
        self.n_gram_size = n_gram_size
        self._n_grams: Counter = Counter()
        self._total_sequences = 0

    def record_sequence(self, sequence: List[str]) -> None:
        if len(sequence) < self.n_gram_size:
            return
        for i in range(len(sequence) - self.n_gram_size + 1):
            n_gram = tuple(sequence[i:i + self.n_gram_size])
            self._n_grams[n_gram] += 1
        self._total_sequences += 1

    def get_top_patterns(self, limit: int = 5) -> List[Pattern]:
        if self._total_sequences == 0:
            return []
        
        top_n_grams = self._n_grams.most_common(limit)
        return [
            Pattern(
                sequence=ng,
                frequency=count,
                confidence=count / self._total_sequences
            )
            for ng, count in top_n_grams
        ]

    def clear(self) -> None:
        self._n_grams.clear()
        self._total_sequences = 0
