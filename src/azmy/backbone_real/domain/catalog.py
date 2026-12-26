from __future__ import annotations
from pathlib import Path

try:
    from backbone_agents.domain.manifest_protocol import DomainLibraryBroker, DomainManifest
except ModuleNotFoundError:
    from azmy.backbone_real.domain.manifest_protocol import DomainLibraryBroker, DomainManifest


def build_default_broker(*, include_isolated_domains: bool = True) -> DomainLibraryBroker:
    """يبني فهرس مكتبة العزل انطلاقاً من المكونات الموجودة مع قابلية التوسع."""
    broker = DomainLibraryBroker()

    broker.register(
        DomainManifest(
            domain="vision_media",
            input_types=("image", "video", "audio", "multimodal"),
            tags=("vision", "photo", "media", "multimodal", "edge"),
            compilers=("multimodal_compilers", "edge"),
            patterns=("vision_pipeline.json", "vision_accelerated.json"),
            templates=(
                "photo_effect_sequential.json",
                "photo_effect_debate.json",
                "vision_pipeline.json",
            ),
            plugins=("vision_checks.py",),
            examples=("templates/applications/photo_effect_sequential.json",),
            tests=(
                "tests/test_vision_checks.py",
                "tests/test_media_analyzers.py",
                "tests/test_multimodal_compilers.py",
                "tests/test_multimodal_ingestion.py",
                "tests/test_complex_media_parsers.py",
            ),
        )
    )

    broker.register(
        DomainManifest(
            domain="security_isolation",
            input_types=("security_audit", "airgap", "crypto", "policy"),
            tags=("security", "isolation", "airgap", "crypto", "safety", "zeroize"),
            compilers=("edge",),
            patterns=("surveillance.json", "router.json"),
            templates=("surveillance.json", "archetypes/human_escalator.md"),
            plugins=("airgap_checks.py", "crypto_checks.py", "edge_checks.py"),
            examples=("isolated/pre_phase14_audit/scripts/audit_system.py",),
            tests=(
                "tests/test_isolation_rules.py",
                "tests/test_isolation_rules_boundaries.py",
                "tests/test_airgap.py",
                "tests/test_crypto.py",
                "tests/test_safety_runner.py",
                "tests/test_security_scanner.py",
            ),
        )
    )

    broker.register(
        DomainManifest(
            domain="workflows_frameworks",
            input_types=("workflow", "graph", "agent_plan", "router"),
            tags=("workflow", "langgraph", "dspy", "haystack", "debate", "router"),
            compilers=(
                "base",
                "test_generator",
                "langgraph",
                "dspy",
                "haystack",
                "pydantic_ai",
                "semantic_kernel",
                "smolagents",
                "autogen",
                "crewai",
                "llamaindex",
            ),
            patterns=("sequential.json", "debate.json", "router.json", "patterns/debate.yaml"),
            templates=(
                "debate_project.json",
                "ecommerce_router.json",
                "telecom_router.json",
            ),
            plugins=("agent_contract.py", "tool_registry.py", "translation_tool.py"),
            examples=("templates/applications/debate_project.json",),
            tests=(
                "tests/test_workflow_compiler.py",
                "tests/test_workflow_engine.py",
                "tests/test_compilers_extended.py",
                "tests/test_test_generator.py",
            ),
        )
    )

    if include_isolated_domains:
        cwd_root = Path("isolated/domains")
        repo_root = Path(__file__).resolve().parents[3] / "isolated/domains"
        isolated_root = cwd_root if cwd_root.exists() else repo_root
        for manifest in load_manifests_from_directory(isolated_root).values():
            broker.register(manifest)

    return broker


def load_manifests_from_directory(domains_root: str | object) -> dict[str, DomainManifest]:
    """يحمّل ملفات manifest.json من مجلدات المجالات المستقلة دون تعديل النواة."""
    import json
    from pathlib import Path

    root = Path(str(domains_root))
    loaded: dict[str, DomainManifest] = {}
    if not root.exists():
        return loaded

    for manifest_path in sorted(root.glob("*/manifest.json")):
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        domain_name = str(data.get("domain") or manifest_path.parent.name).strip()
        if not domain_name:
            continue
        loaded[domain_name] = DomainManifest(
            domain=domain_name,
            input_types=tuple(data.get("input_types", ())),
            tags=tuple(data.get("tags", ())),
            compilers=tuple(data.get("compilers", ())),
            patterns=tuple(data.get("patterns", ())),
            templates=tuple(data.get("templates", ())),
            plugins=tuple(data.get("plugins", ())),
            examples=tuple(data.get("examples", ())),
            tests=tuple(data.get("tests", ())),
            shared_pipelines=tuple(
                data.get("shared_pipelines", ("security_pipeline", "test_pipeline"))
            ),
        )
    return loaded
