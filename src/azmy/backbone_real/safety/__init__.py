"""Safety Guardrails — v8.0 (Sovereign Tactical OS).

Checks for network isolation, fallback state, and hard constraints.
"""
from __future__ import annotations

from importlib import import_module as _import_module

NETWORK_INDICATORS = [
    "requests", "urllib", "http", "https", "socket", "api_call",
    "openai", "google_genai", "anthropic", "langchain_google_genai",
    "external_api", "webhook", "curl", "wget"
]


def check_network_isolation(project: dict) -> tuple[bool, str]:
    """Ensure no external network calls are declared in agent identities."""
    agents = project.get("agents", [])
    violations = []
    for a in agents:
        identity = (a.get("identity") or "").lower()
        for indicator in NETWORK_INDICATORS:
            if indicator in identity:
                violations.append(f"{a.get('role_id')} → {indicator}")
    if violations:
        return False, f"استدعاءات شبكية ممنوعة: {violations[:3]}"
    return True, f"صفر استدعاءات شبكية ({len(agents)} وكيل)"


def check_fallback_state(project: dict) -> tuple[bool, str]:
    """Ensure escalation.human_escalator or fallback_state is defined."""
    escalation = project.get("escalation") or {}
    fallback = escalation.get("fallback_state") or escalation.get("human_escalator")
    if not fallback:
        return False, "لا توجد حالة طوارئ (fallback_state أو human_escalator)"
    return True, f"حالة طوارئ: {fallback}"


_LAZY_EXPORTS: dict[str, tuple[str, str | None]] = {
    "FallbackHandler": (".fallback_actions", "FallbackHandler"),
    "Watchdog": (".watchdog", "Watchdog"),
}

__all__ = [
    "NETWORK_INDICATORS",
    "check_network_isolation",
    "check_fallback_state",
    *_LAZY_EXPORTS.keys(),
]


def __getattr__(name: str):
    target = _LAZY_EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    mod_name, attr_name = target
    mod = _import_module(mod_name, package=__name__)
    value = mod if attr_name is None else getattr(mod, attr_name)
    globals()[name] = value
    return value
