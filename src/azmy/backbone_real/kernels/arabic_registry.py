"""Standard isolated Arabic addons and agents registered through AgentPipeManager."""
from __future__ import annotations

from typing import Any

from . import AddonSpec, AgentPipeManager, pipe_manager


def _medical_triage_handler(payload: dict[str, Any]) -> dict[str, Any]:
    symptoms = str(payload.get("symptoms", "")).strip()
    return {
        "domain": "medical",
        "triage_summary": f"فرز سريري مبدئي عربي: {symptoms}",
        "requires_physician_review": True,
    }


def _legal_clause_handler(payload: dict[str, Any]) -> dict[str, Any]:
    clause = str(payload.get("clause", "")).strip()
    return {
        "domain": "legal",
        "clause_summary": f"مراجعة بند قانوني عربي: {clause}",
        "compliance_check": "requires_counsel_review",
    }


def _education_tutor_handler(payload: dict[str, Any]) -> dict[str, Any]:
    topic = str(payload.get("topic", "")).strip()
    level = str(payload.get("level", "intermediate")).strip() or "intermediate"
    return {
        "domain": "education",
        "level": level,
        "lesson_outline": f"خطة شرح مبسطة بالعربية للموضوع: {topic}",
    }


def _defense_analysis_handler(payload: dict[str, Any]) -> dict[str, Any]:
    scenario = str(payload.get("scenario", "")).strip()
    return {
        "domain": "defense",
        "assessment": f"تحليل سيناريو دفاعي عربي: {scenario}",
        "classification": "isolated_domain_review",
    }


def _cultural_archive_handler(payload: dict[str, Any]) -> dict[str, Any]:
    subject = str(payload.get("subject", "")).strip()
    return {
        "domain": "cultural",
        "heritage_note": f"توثيق ومراجعة ثقافية عربية: {subject}",
    }


def _code_reviewer_handler(payload: dict[str, Any]) -> dict[str, Any]:
    snippet = str(payload.get("code", ""))
    return {
        "domain": "code",
        "lines": len(snippet.splitlines()),
        "review_note": "مراجعة برمجية عربية مع الالتزام بالمعايير",
    }


STANDARD_ARABIC_ADDONS: tuple[AddonSpec, ...] = (
    AddonSpec(
        name="ar_medical_triage",
        module_path="backbone_agents.kernels.domain_kernel",
        allowed_kernels=frozenset({"domain"}),
        agent_name="arabic_medical_triage_agent",
        handler=_medical_triage_handler,
    ),
    AddonSpec(
        name="ar_legal_clause_checker",
        module_path="backbone_agents.kernels.domain_kernel",
        allowed_kernels=frozenset({"domain"}),
        agent_name="arabic_legal_clause_agent",
        handler=_legal_clause_handler,
    ),
    AddonSpec(
        name="ar_education_tutor",
        module_path="backbone_agents.kernels.domain_kernel",
        allowed_kernels=frozenset({"domain", "brain"}),
        agent_name="arabic_education_tutor_agent",
        handler=_education_tutor_handler,
    ),
    AddonSpec(
        name="ar_defense_analyst",
        module_path="backbone_agents.kernels.domain_kernel",
        allowed_kernels=frozenset({"domain"}),
        agent_name="arabic_defense_analyst_agent",
        handler=_defense_analysis_handler,
    ),
    AddonSpec(
        name="ar_cultural_curator",
        module_path="backbone_agents.kernels.domain_kernel",
        allowed_kernels=frozenset({"domain", "brain"}),
        agent_name="arabic_cultural_curator_agent",
        handler=_cultural_archive_handler,
    ),
    AddonSpec(
        name="ar_code_reviewer",
        module_path="backbone_agents.kernels.code_kernel",
        allowed_kernels=frozenset({"code"}),
        agent_name="arabic_code_reviewer_agent",
        handler=_code_reviewer_handler,
    ),
)


def register_standard_arabic_addons(manager: AgentPipeManager = pipe_manager) -> list[str]:
    registered: list[str] = []
    for spec in STANDARD_ARABIC_ADDONS:
        if spec.name not in manager._addons:
            manager.register_addon(spec)
        registered.append(spec.name)
    return registered
