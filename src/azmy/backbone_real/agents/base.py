"""الفئة الأساسية للوكلاء — بنية فقط، لا منطق."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, List, Dict
from datetime import datetime


@dataclass
class AgentMemory:
    """ذاكرة الوكيل — سياق خطواته فقط."""
    data: Dict[str, Any] = field(default_factory=dict)
    
    def save(self, key: str, value: Any) -> None:
        self.data[key] = value
    
    def load(self, key: str, default: Any = None) -> Any:
        return self.data.get(key, default)
    
    def clear(self) -> None:
        self.data.clear()


@dataclass
class AgentStep:
    """خطوة تنفيذ واحدة."""
    name: str
    action: str
    result: Any = None
    timestamp: datetime = field(default_factory=datetime.now)
    success: bool = True


@dataclass
class AgentDecision:
    """قرار الوكيل."""
    action: str
    reason: str
    confidence: float = 1.0
    metadata: Dict[str, Any] = field(default_factory=dict)


class BaseAgent:
    """الفئة الأساسية — بنية فقط، لا منطق تنفيذ."""
    
    def __init__(self, name: str, llm_client: Any = None):
        self.name = name
        self.memory = AgentMemory()
        self.steps: List[AgentStep] = []
        self.decisions: List[AgentDecision] = []
        # LLM client (اختياري — إذا لم يُمرر، rule-based)
        if llm_client is None:
            try:
                from backbone_agents.llm_integration.gemini_client import GeminiClient
                llm_client = GeminiClient()
            except Exception:
                llm_client = None
        self.llm_client = llm_client

    def query_llm(self, prompt: str, **kwargs) -> str | None:
        """استعلام LLM (اختياري). يعيد None إذا LLM غير متاح."""
        if self.llm_client is None:
            return None
        try:
            return self.llm_client.query(self.name, prompt, **kwargs)
        except Exception:
            return None

    def is_llm_available(self) -> bool:
        """هل LLM متاح؟"""
        return self.llm_client is not None and getattr(self.llm_client, "is_available", lambda: False)()
    
    def add_step(self, name: str, action: str, result: Any = None, success: bool = True) -> None:
        step = AgentStep(name=name, action=action, result=result, success=success)
        self.steps.append(step)
    
    def make_decision(self, action: str, reason: str, confidence: float = 1.0, **metadata) -> AgentDecision:
        decision = AgentDecision(
            action=action,
            reason=reason,
            confidence=confidence,
            metadata=metadata
        )
        self.decisions.append(decision)
        return decision
    
    async def run(self, input_data: Any) -> Any:
        """يجب تطبيقه في الفئات الفرعية."""
        raise NotImplementedError("يجب تطبيق run() في الفئات الفرعية")
    
    def get_status(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "steps_count": len(self.steps),
            "decisions_count": len(self.decisions),
            "memory_size": len(self.memory.data)
        }
