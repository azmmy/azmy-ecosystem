"""Evolution schema — v8.11.0a1.

Defines the contract of a 'suggestion' produced by evolve/* and consumed by applier.
This is the source of truth for evolve's output shape (per Engineering Covenant R1).
"""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Any


class SuggestionType(str, Enum):
    """Six supported evolution suggestion types."""
    RETRY = "retry"
    TIMEOUT = "timeout"
    TEMPLATE = "template"
    SUBAGENT = "subagent"
    PROMPT = "prompt"
    COST = "cost"


@dataclass
class Suggestion:
    """A single suggested contract improvement."""
    suggestion_id: str
    type: SuggestionType
    target: str
    from_value: Any
    to_value: Any
    reason: str
    source: str  # "heuristic" | "gemini"
    confidence: float  # 0.0 - 1.0
    signature: str = ""  # ed25519:... (optional, filled by applier)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["type"] = self.type.value
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Suggestion":
        data = dict(d)
        data["type"] = SuggestionType(data["type"])
        return cls(**data)


@dataclass
class EvolutionPlan:
    """A set of suggestions produced in one evolve run."""
    project: str
    contract_hash: str
    suggestions: list[Suggestion] = field(default_factory=list)
    generated_by: str = "heuristic"  # "heuristic" | "gemini" | "hybrid"
    gemini_used: bool = False

    def to_dict(self) -> dict:
        return {
            "project": self.project,
            "contract_hash": self.contract_hash,
            "suggestions": [s.to_dict() for s in self.suggestions],
            "generated_by": self.generated_by,
            "gemini_used": self.gemini_used,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "EvolutionPlan":
        return cls(
            project=d["project"],
            contract_hash=d["contract_hash"],
            suggestions=[Suggestion.from_dict(s) for s in d["suggestions"]],
            generated_by=d.get("generated_by", "heuristic"),
            gemini_used=d.get("gemini_used", False),
        )
