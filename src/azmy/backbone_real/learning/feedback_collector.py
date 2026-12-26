"""
Feedback Collector - جامع التغذية الراجعة
يجمع ويخزن تقييمات الأداء للوكلاء أو الإجراءات.
Zero external dependencies. Thread-safe.
"""
import threading
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime

@dataclass
class FeedbackEntry:
    target_id: str
    action: str
    score: float  # -1.0 to 1.0
    comment: str = ""
    timestamp: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "target_id": self.target_id,
            "action": self.action,
            "score": self.score,
            "comment": self.comment,
            "timestamp": self.timestamp.isoformat()
        }

class FeedbackCollector:
    def __init__(self, max_history: int = 1000):
        self._max_history = max_history
        self._feedback: List[FeedbackEntry] = []
        self._lock = threading.Lock()

    def add_feedback(self, target_id: str, action: str, score: float, comment: str = "") -> FeedbackEntry:
        if not (-1.0 <= score <= 1.0):
            raise ValueError("Score must be between -1.0 and 1.0")
        
        entry = FeedbackEntry(target_id=target_id, action=action, score=score, comment=comment)
        
        with self._lock:
            self._feedback.append(entry)
            if len(self._feedback) > self._max_history:
                self._feedback.pop(0)
        return entry

    def get_average_score(self, target_id: str, action: Optional[str] = None) -> float:
        with self._lock:
            relevant = [
                f for f in self._feedback 
                if f.target_id == target_id and (action is None or f.action == action)
            ]
            if not relevant:
                return 0.0
            return sum(f.score for f in relevant) / len(relevant)

    def get_recent_feedback(self, target_id: str, limit: int = 10) -> List[FeedbackEntry]:
        with self._lock:
            relevant = [f for f in self._feedback if f.target_id == target_id]
            return relevant[-limit:]
