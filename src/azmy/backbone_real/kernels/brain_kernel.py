"""Central BrainKernel with dynamic Arabic execution patterns, specialist selection, and LLM routing."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from . import audit_kernel
from .base import BaseKernel

EXECUTION_PATTERNS = ("Sequential", "Parallel", "Adaptive", "Debate", "Hierarchical")


@dataclass
class ArabicContextProfile:
    """Arabic linguistic and cultural framing profile for prompts and responses."""

    dialect_or_register: str = "MSA_and_Cultural_Aware"
    honorific_and_politeness: bool = True
    cultural_sensitivity_check: bool = True

    def wrap_prompt(self, task: str, specialist: str, pattern: str) -> str:
        header = (
            "[السياق العربي والثقافي: أجب بلغة عربية فصيحة واضحة ومناسبة ثقافياً مع مراعاة الدقة والسياق]"
        )
        return f"{header}\n[النمط: {pattern} | التخصص: {specialist}]\nالمهمة: {task.strip()}"


@dataclass
class PatternSelector:
    """Dynamically selects an execution pattern based on task structure or explicit plan."""

    def select(
        self, task: str, preferred_pattern: Optional[str] = None
    ) -> str:
        if preferred_pattern:
            matched = next(
                (
                    p
                    for p in EXECUTION_PATTERNS
                    if p.lower() == preferred_pattern.lower()
                ),
                None,
            )
            if matched:
                return matched
            raise ValueError(f"Unsupported execution pattern: {preferred_pattern!r}")

        text = (task or "").strip()
        lowered = text.lower()
        if any(k in text for k in ("مناظرة", "نقاش", "رأي ورأي آخر", "مقارنة آراء")) or any(
            k in lowered for k in ("debate", "pros and cons")
        ):
            return "Debate"
        if any(k in text for k in ("هرمي", "إشراف", "قيادة", "تفويض")) or any(
            k in lowered for k in ("hierarchical", "supervisor")
        ):
            return "Hierarchical"
        if any(k in text for k in ("بالتوازي", "معاً", "متزامن", "عدة محاور")) or any(
            k in lowered for k in ("parallel", "concurrent")
        ):
            return "Parallel"
        if any(k in text for k in ("متكيف", "ديناميكي", "حسب النتيجة")) or any(
            k in lowered for k in ("adaptive", "dynamic")
        ):
            return "Adaptive"
        return "Sequential"


@dataclass
class SpecialistSelector:
    """Selects Arabic-capable specialists and maps them to target kernels."""

    _RULES: List[tuple[tuple[str, ...], str, str]] = field(
        default_factory=lambda: [
            (("كود", "برمجة", "بايثون", "مترجم", "ast", "code", "python"), "arabic_code_specialist", "code"),
            (
                ("صورة", "فيديو", "صوت", "وسائط", "رؤية", "vision", "audio", "video"),
                "arabic_vision_specialist",
                "vision",
            ),
            (
                ("طبي", "قانوني", "تعليمي", "دفاعي", "ثقافي", "أدب", "فقه", "medical", "legal", "education"),
                "arabic_domain_specialist",
                "domain",
            ),
        ]
    )

    def select(self, task: str) -> Dict[str, str]:
        text = (task or "").strip()
        lowered = text.lower()
        for keywords, specialist, kernel_hint in self._RULES:
            if any(k in text or k in lowered for k in keywords):
                return {
                    "specialist": specialist,
                    "kernel": kernel_hint,
                    "language": "ar",
                }
        return {
            "specialist": "arabic_general_reasoner",
            "kernel": "brain",
            "language": "ar",
        }


class Router:
    """Routes wrapped Arabic tasks through an LLM callable or lazy orchestrator fallback."""

    def __init__(
        self, llm_callable: Optional[Callable[[str], str]] = None
    ) -> None:
        self._llm_callable = llm_callable

    def set_llm_callable(self, llm_callable: Callable[[str], str]) -> None:
        self._llm_callable = llm_callable

    def _default_arabic_llm(self, prompt: str) -> str:
        """Attempts lazy integration with backbone_agents.llm_integration or returns structured Arabic response."""
        try:
            from backbone_agents import llm_integration  # noqa: F401
        except Exception:
            pass
        return f"استجابة عربية منسقة للموجه التالي:\n{prompt}"

    def route(
        self, prompt: str, pattern: str, specialist: str
    ) -> Dict[str, Any]:
        audit_kernel.inspect_text(prompt, source="brain_prompt")
        handler = self._llm_callable or self._default_arabic_llm
        raw_output = handler(prompt)
        inspection = audit_kernel.inspect_text(raw_output, source="brain_output")
        audit_kernel.record("brain_route", pattern, "ok", f"specialist={specialist}")
        return {
            "pattern": pattern,
            "specialist": specialist,
            "output": raw_output,
            "audit_verdict": inspection["verdict"],
        }


class BrainKernel(BaseKernel):
    """Central coordinator kernel with dynamic Arabic execution patterns and LLM routing."""

    name: str = "brain"

    def __init__(
        self, llm_callable: Optional[Callable[[str], str]] = None
    ) -> None:
        super().__init__()
        self._loaded = True
        self.arabic_profile = ArabicContextProfile()
        self.pattern_selector = PatternSelector()
        self.specialist_selector = SpecialistSelector()
        self.router = Router(llm_callable=llm_callable)
        audit_kernel.record("lifecycle", "brain_kernel_init", "ok", "BrainKernel initialized")

    def execute(
        self,
        task: str,
        preferred_pattern: Optional[str] = None,
        llm_callable: Optional[Callable[[str], str]] = None,
    ) -> Dict[str, Any]:
        if llm_callable is not None:
            self.router.set_llm_callable(llm_callable)
        pattern = self.pattern_selector.select(
            task, preferred_pattern=preferred_pattern
        )
        spec_info = self.specialist_selector.select(task)
        wrapped_prompt = self.arabic_profile.wrap_prompt(
            task=task,
            specialist=spec_info["specialist"],
            pattern=pattern,
        )
        routed = self.router.route(
            prompt=wrapped_prompt,
            pattern=pattern,
            specialist=spec_info["specialist"],
        )
        return {
            "pattern": pattern,
            "specialist": spec_info["specialist"],
            "recommended_kernel": spec_info["kernel"],
            "language": spec_info["language"],
            "prompt": wrapped_prompt,
            "result": routed["output"],
            "audit_verdict": routed["audit_verdict"],
        }

    def dispatch(
        self,
        task: str,
        payload: dict | None = None,
        pattern: str | None = None,
        llm_callable=None,
    ) -> dict:
        """Executes BrainKernel reasoning and delegates to the target kernel pipe if applicable."""
        from . import get_kernel, pipe_manager

        selected_pattern = pattern or self.pattern_selector.select(task)
        base_out = self.execute(task, llm_callable=llm_callable)
        base_out["pattern"] = selected_pattern
        target_kernel = base_out.get("recommended_kernel")
        extra = dict(payload or {})
        delegation = None

        if target_kernel == "code":
            code_k = get_kernel("code")
            delegation = code_k.analyze_or_generate(
                source_or_spec=extra.get("source", task),
                language=extra.get("language", "python"),
                mode=extra.get("mode", "analyze"),
            )
        elif target_kernel == "vision":
            vision_k = get_kernel("vision")
            delegation = vision_k.process_media(
                media_ref=extra.get("media_ref", "stream://ar_input"),
                modality=extra.get("modality", "image"),
                task=extra.get("task", task),
            )
        elif target_kernel == "domain":
            domain_k = get_kernel("domain")
            delegation = domain_k.resolve_domain(task=task, domain=extra.get("domain"))

        addon_name = extra.get("addon")
        addon_result = None
        if addon_name:
            addon_payload = extra.get("addon_payload", extra)
            inv = pipe_manager.invoke(target_kernel, addon_name, addon_payload)
            addon_result = {
                "addon": inv.target_addon,
                "agent": inv.agent_name,
                "status": inv.status,
                "result": inv.result,
            }

        base_out["delegation"] = delegation
        base_out["addon_invocation"] = addon_result
        return base_out

    def status(self) -> Dict[str, Any]:
        return {
            "kernel": self.name,
            "loaded": self._loaded,
            "patterns": list(EXECUTION_PATTERNS),
            "language": "ar",
        }
