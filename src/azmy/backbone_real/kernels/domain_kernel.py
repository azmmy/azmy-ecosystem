"""Lazy-loaded, isolated DomainKernel routing domain tasks through AgentPipeManager."""
from __future__ import annotations

from typing import Any, Dict, Optional

def _audit():
    import sys
    pkg = sys.modules.get("backbone_agents.kernels")
    inst = getattr(pkg, "audit_kernel", None) if pkg is not None else None
    if inst is not None and hasattr(inst, "record"):
        return inst
    from .audit_kernel import AuditKernel
    return AuditKernel(auto_start=True)

from .base import BaseKernel, IsolationError
from .pipes import pipe_manager

SUPPORTED_DOMAINS: Dict[str, str] = {
    "medical": "النطاق الطبي والصحي العربي",
    "legal": "النطاق القانوني والتشريعي العربي",
    "education": "النطاق التعليمي والأكاديمي العربي",
    "defense": "النطاق الدفاعي والأمني المتخصص",
    "cultural": "النطاق الثقافي واللغوي العربي",
}


class DomainKernel(BaseKernel):
    """Strictly isolated kernel for domain-specific Arabic reasoning via pipes."""

    name: str = "domain"
    allowed_addons = frozenset({"domain_catalog_addon"})

    def resolve_domain(self, task: str, domain: Optional[str] = None) -> Dict[str, Any]:
        selected = (domain or "").strip().lower()
        if not selected:
            text = (task or "").strip()
            lowered = text.lower()
            if any(w in text or w in lowered for w in ("طب", "صحة", "علاج", "سريري", "medical", "health")):
                selected = "medical"
            elif any(w in text or w in lowered for w in ("قانون", "عقد", "تشريع", "محكمة", "legal", "law")):
                selected = "legal"
            elif any(w in text or w in lowered for w in ("تعليم", "منهج", "شرح", "درس", "education", "study")):
                selected = "education"
            elif any(w in text or w in lowered for w in ("دفاع", "أمن", "ردع", "استطلاع", "defense", "security")):
                selected = "defense"
            else:
                selected = "cultural"

        if selected not in SUPPORTED_DOMAINS:
            raise ValueError(f"Unsupported domain: {selected!r}")

        try:
            inv = pipe_manager.invoke(
                source_kernel=self.name,
                addon_name="domain_catalog_addon",
                payload={"task": task, "domain": selected},
            )
            self._loaded = True
        except IsolationError as exc:
            _audit().record("domain_kernel", "isolation_blocked", "denied", str(exc))
            raise

        _audit().record("domain_kernel", "resolve_domain", "ok", f"domain={selected}")
        return {
            "kernel": self.name,
            "domain": selected,
            "domain_label_ar": SUPPORTED_DOMAINS[selected],
            "agent": inv.agent_name,
            "invocation_id": inv.invocation_id,
            "language": "ar",
            "cultural_alignment": "high",
        }

    def status(self) -> Dict[str, Any]:
        return {
            "kernel": self.name,
            "loaded": self._loaded,
            "allowed_addons": sorted(self._allowed_addons),
            "supported_domains": list(SUPPORTED_DOMAINS.keys()),
            "submodules": list(self._submodules.keys()),
        }
