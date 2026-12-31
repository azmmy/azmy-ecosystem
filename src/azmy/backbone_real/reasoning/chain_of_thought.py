"""
Chain-of-Thought (CoT) Reasoning Engine
محرك استدلال متقدم يتيح التفكير متعدد الخطوات.
Zero external dependencies. Strictly lazy-loaded.
"""
from typing import List, Dict, Any, Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime
import hashlib

@dataclass
class ThoughtStep:
    step_id: str
    content: str
    reasoning: str
    confidence: float
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "step_id": self.step_id, "content": self.content,
            "reasoning": self.reasoning, "confidence": self.confidence,
            "timestamp": self.timestamp.isoformat(), "metadata": self.metadata
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ThoughtStep':
        return cls(
            step_id=data["step_id"], content=data["content"],
            reasoning=data["reasoning"], confidence=data["confidence"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            metadata=data.get("metadata", {})
        )

@dataclass
class ChainOfThought:
    chain_id: str
    problem: str
    steps: List[ThoughtStep] = field(default_factory=list)
    final_answer: Optional[str] = None
    total_confidence: float = 0.0
    created_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def add_step(self, step: ThoughtStep) -> None:
        self.steps.append(step)
        self.total_confidence = sum(s.confidence for s in self.steps) / len(self.steps) if self.steps else 0.0

    def complete(self, final_answer: str) -> None:
        self.final_answer = final_answer
        self.completed_at = datetime.now()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "chain_id": self.chain_id, "problem": self.problem,
            "steps": [s.to_dict() for s in self.steps], "final_answer": self.final_answer,
            "total_confidence": self.total_confidence,
            "created_at": self.created_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "metadata": self.metadata
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ChainOfThought':
        return cls(
            chain_id=data["chain_id"], problem=data["problem"],
            steps=[ThoughtStep.from_dict(s) for s in data["steps"]],
            final_answer=data.get("final_answer"),
            total_confidence=data.get("total_confidence", 0.0),
            created_at=datetime.fromisoformat(data["created_at"]),
            completed_at=datetime.fromisoformat(data["completed_at"]) if data.get("completed_at") else None,
            metadata=data.get("metadata", {})
        )

class ChainOfThoughtEngine:
    def __init__(self):
        self.chains: Dict[str, ChainOfThought] = {}
        self.step_generators: Dict[str, Callable] = {}

    def generate_chain_id(self, problem: str) -> str:
        return hashlib.sha256(f"{problem}:{datetime.now().isoformat()}".encode()).hexdigest()[:16]

    def create_chain(self, problem: str, metadata: Optional[Dict[str, Any]] = None) -> ChainOfThought:
        chain = ChainOfThought(chain_id=self.generate_chain_id(problem), problem=problem, metadata=metadata or {})
        self.chains[chain.chain_id] = chain
        return chain

    def add_step(
        self,
        chain_id: str,
        content: str,
        reasoning: str,
        confidence: float,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> ThoughtStep:
        if chain_id not in self.chains:
            raise ValueError(f"Chain {chain_id} not found")
        chain = self.chains[chain_id]
        step = ThoughtStep(
            step_id=hashlib.md5(f"{chain_id}:{len(chain.steps)}".encode()).hexdigest()[:12],
            content=content, reasoning=reasoning, confidence=max(0.0, min(1.0, confidence)), metadata=metadata or {}
        )
        chain.add_step(step)
        return step

    def complete_chain(self, chain_id: str, final_answer: str) -> ChainOfThought:
        if chain_id not in self.chains:
            raise ValueError(f"Chain {chain_id} not found")
        self.chains[chain_id].complete(final_answer)
        return self.chains[chain_id]

    def get_statistics(self) -> Dict[str, Any]:
        total = len(self.chains)
        completed = sum(1 for c in self.chains.values() if c.final_answer is not None)
        avg_conf = sum(c.total_confidence for c in self.chains.values()) / total if total > 0 else 0.0
        return {
            "total_chains": total,
            "completed_chains": completed,
            "pending_chains": total - completed,
            "average_confidence": round(avg_conf, 3),
        }
