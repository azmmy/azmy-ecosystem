from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DomainManifest:
    """تعريف مستقل لمجال واحد داخل مكتبة المعزل."""

    domain: str
    input_types: tuple[str, ...] = ()
    tags: tuple[str, ...] = ()
    compilers: tuple[str, ...] = ()
    patterns: tuple[str, ...] = ()
    templates: tuple[str, ...] = ()
    plugins: tuple[str, ...] = ()
    examples: tuple[str, ...] = ()
    tests: tuple[str, ...] = ()
    shared_pipelines: tuple[str, ...] = ("security_pipeline", "test_pipeline")


@dataclass(frozen=True)
class DomainResourceRequest:
    """طلب يرسله وكيل المجال لسحب موارد وسياقات محددة فقط."""

    domain: str
    input_type: str
    tags: tuple[str, ...] = ()
    include_tests: bool = True
    full_suite: bool = False
    urgent: bool = False


@dataclass(frozen=True)
class ScopedTestPlan:
    """الاختبارات المفرزة للسياق الحالي فقط."""

    domain: str
    selected_tests: tuple[str, ...]
    is_full_suite: bool = False
    reason: str = "context_scoped"


class DomainLibraryBroker:
    """وسيط خفيف يربط وكيل المجال بفهرس الموارد ويفصل الاختبارات حسب السياق."""

    def __init__(self, manifests: dict[str, DomainManifest] | None = None) -> None:
        self._manifests: dict[str, DomainManifest] = dict(manifests or {})

    def register(self, manifest: DomainManifest) -> None:
        self._manifests[manifest.domain] = manifest

    def get_manifest(self, domain: str) -> DomainManifest | None:
        return self._manifests.get(domain)

    def resolve_resources(self, req: DomainResourceRequest) -> dict[str, tuple[str, ...]]:
        manifest = self._manifests.get(req.domain)
        if manifest is None:
            return {
                "compilers": (),
                "patterns": (),
                "templates": (),
                "plugins": (),
                "examples": (),
                "tests": (),
            }

        def _filter_by_tags(items: tuple[str, ...]) -> tuple[str, ...]:
            if not req.tags:
                return items
            matched = tuple(
                item for item in items if any(tag.lower() in item.lower() for tag in req.tags)
            )
            return matched or items

        tests_out: tuple[str, ...] = ()
        if req.include_tests:
            tests_out = manifest.tests if req.full_suite else _filter_by_tags(manifest.tests)

        return {
            "compilers": _filter_by_tags(manifest.compilers),
            "patterns": _filter_by_tags(manifest.patterns),
            "templates": _filter_by_tags(manifest.templates),
            "plugins": manifest.plugins,
            "examples": manifest.examples,
            "tests": tests_out,
        }

    def build_test_plan(self, req: DomainResourceRequest) -> ScopedTestPlan:
        if req.full_suite:
            manifest = self._manifests.get(req.domain)
            all_tests = manifest.tests if manifest else ()
            return ScopedTestPlan(
                domain=req.domain,
                selected_tests=all_tests,
                is_full_suite=True,
                reason="gate_or_explicit_full_suite",
            )

        resources = self.resolve_resources(
            DomainResourceRequest(
                domain=req.domain,
                input_type=req.input_type,
                tags=req.tags,
                include_tests=True,
                full_suite=False,
                urgent=req.urgent,
            )
        )
        return ScopedTestPlan(
            domain=req.domain,
            selected_tests=resources["tests"],
            is_full_suite=False,
            reason="domain_and_context_filtered",
        )
