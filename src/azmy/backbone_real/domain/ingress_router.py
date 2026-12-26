from __future__ import annotations

from dataclasses import dataclass

try:
    from backbone_agents.domain.domain_dispatcher import DomainAgentDispatcher, DomainExecutionPlan
except ModuleNotFoundError:
    from azmy.backbone_real.domain.domain_dispatcher import DomainAgentDispatcher, DomainExecutionPlan


@dataclass(frozen=True)
class IncomingPayload:
    """مدخل خام يدخل النظام ويُعرَّف مبدئياً قبل توجيهه لوكيل المجال."""

    source: str
    kind: str
    domain_hint: str | None = None
    tags: tuple[str, ...] = ()
    full_suite: bool = False
    urgent: bool = False


class SimpleIngressIdentityAgent:
    """وكيل بسيط يحدد هوية المدخل ومجاله لحظة الدخول ويستدعي وكيل المجال فقط."""

    KIND_TO_DOMAIN: dict[str, str] = {
        "image": "vision_media",
        "video": "vision_media",
        "audio": "vision_media",
        "multimodal": "vision_media",
        "security_audit": "security_isolation",
        "airgap": "security_isolation",
        "crypto": "security_isolation",
        "workflow": "workflows_frameworks",
        "graph": "workflows_frameworks",
        "router": "workflows_frameworks",
    }

    def __init__(self, dispatcher: DomainAgentDispatcher) -> None:
        self.dispatcher = dispatcher

    def identify_domain(self, payload: IncomingPayload) -> str:
        if payload.domain_hint:
            return payload.domain_hint.strip()
        return self.KIND_TO_DOMAIN.get(payload.kind.lower().strip(), "general")

    def route_and_prepare(
        self,
        payload: IncomingPayload,
        *,
        extra_pipelines: tuple[str, ...] = (),
    ) -> DomainExecutionPlan:
        domain = self.identify_domain(payload)
        return self.dispatcher.prepare_for_input(
            domain=domain,
            input_type=payload.kind,
            tags=payload.tags,
            full_suite=payload.full_suite,
            urgent=payload.urgent,
            extra_pipelines=extra_pipelines,
        )
