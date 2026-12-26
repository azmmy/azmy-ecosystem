"""Strict Air-Gapped Linter checks — v8.5 (Dual-Mode).

Checks:
- check_air_gapped_strict: if execution_mode.offline_strict is True,
  reject any network indicators in agent identities/tools.
"""
from __future__ import annotations


NETWORK_INDICATORS = [
    "requests", "urllib", "http", "https", "socket", "api_call",
    "openai", "google_genai", "anthropic", "langchain_google_genai",
    "external_api", "webhook", "curl", "wget", "cloud", "remote",
]


def check_air_gapped_strict(project: dict) -> tuple[bool, str]:
    """إذا كان offline_strict=True، يمنع أي شبكة.

    إذا كان offline_strict=False، يسمح (تخطي).
    """
    execution_mode = project.get("execution_mode") or {}
    offline_strict = execution_mode.get("offline_strict", True)

    if not offline_strict:
        return True, "تخطي (offline_strict=False — وضع سحابي)"

    # offline_strict=True → افحص كل الوكلاء
    agents = project.get("agents", [])
    violations = []
    for a in agents:
        identity = (a.get("identity") or "").lower()
        tools = a.get("tools", [])
        for indicator in NETWORK_INDICATORS:
            if indicator in identity:
                violations.append(f"{a.get('role_id')}: identity يحتوي '{indicator}'")
            for tool in tools:
                if indicator in tool.lower():
                    violations.append(f"{a.get('role_id')}: tool '{tool}' يحتوي '{indicator}'")

    if violations:
        return False, f"Air-Gapped Strict: {violations[:3]}"
    return True, f"صفر شبكة ({len(agents)} وكيل، offline_strict=True)"
