from __future__ import annotations

from dataclasses import dataclass

try:
    from backbone_agents.domain.manifest_protocol import DomainLibraryBroker, DomainResourceRequest, ScopedTestPlan
except ModuleNotFoundError:
    from azmy.backbone_real.domain.manifest_protocol import DomainLibraryBroker, DomainResourceRequest, ScopedTestPlan


@dataclass(frozen=True)
class DomainExecutionPlan:
    """خطة تنفيذ موحدة لوكيل المجال دون تشغيل اختبارات خارج السياق."""

    domain: str
    input_type: str
    resources: dict[str, tuple[str, ...]]
    shared_pipelines: tuple[str, ...]
    test_plan: ScopedTestPlan


class DomainAgentDispatcher:
    """يربط هوية المدخل بوكيل المجال المناسب ويحصر الموارد والاختبارات والأنابيب."""

    def __init__(self, broker: DomainLibraryBroker) -> None:
        self.broker = broker

    def prepare_for_input(
        self,
        domain: str,
        input_type: str,
        tags: tuple[str, ...] = (),
        *,
        full_suite: bool = False,
        urgent: bool = False,
        extra_pipelines: tuple[str, ...] = (),
    ) -> DomainExecutionPlan:
        manifest = self.broker.get_manifest(domain)
        req = DomainResourceRequest(
            domain=domain,
            input_type=input_type,
            tags=tags,
            include_tests=True,
            full_suite=full_suite,
            urgent=urgent,
        )
        resources = self.broker.resolve_resources(req)
        test_plan = self.broker.build_test_plan(req)

        base_pipelines = manifest.shared_pipelines if manifest else ("test_pipeline",)
        combined_pipelines = tuple(dict.fromkeys((*base_pipelines, *extra_pipelines)))

        return DomainExecutionPlan(
            domain=domain,
            input_type=input_type,
            resources=resources,
            shared_pipelines=combined_pipelines,
            test_plan=test_plan,
        )
