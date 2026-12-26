from __future__ import annotations

import json
from pathlib import Path

try:
    from backbone_agents.domain.manifest_protocol import DomainManifest
except ModuleNotFoundError:
    from azmy.backbone_real.domain.manifest_protocol import DomainManifest


def create_domain_workspace(
    base_dir: Path,
    domain: str,
    *,
    input_types: tuple[str, ...] = (),
    tags: tuple[str, ...] = (),
    compilers: tuple[str, ...] = (),
    plugins: tuple[str, ...] = (),
    shared_pipelines: tuple[str, ...] = ("security_pipeline", "test_pipeline"),
) -> DomainManifest:
    """ينشئ مجلد مجال مستقلاً بمكوناته القياسية ويعيد DomainManifest جاهزاً للتسجيل."""
    domain_root = base_dir / domain
    subdirs = ("tools_and_plugins", "templates", "patterns", "tests", "examples")
    for sub in subdirs:
        (domain_root / sub).mkdir(parents=True, exist_ok=True)

    sample_example = domain_root / "examples" / f"{domain}_sample.json"
    if not sample_example.exists():
        sample_example.write_text(
            json.dumps({"domain": domain, "mode": "demo", "tags": list(tags)}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    sample_test = domain_root / "tests" / f"test_{domain}_smoke.py"
    if not sample_test.exists():
        sample_test.write_text(
            f'def test_{domain}_scaffold_ready() -> None:\n    assert "{domain}" != ""\n',
            encoding="utf-8",
        )

    manifest = DomainManifest(
        domain=domain,
        input_types=input_types,
        tags=tags,
        compilers=compilers,
        patterns=(f"{domain}/patterns/",),
        templates=(f"{domain}/templates/",),
        plugins=plugins or (f"{domain}/tools_and_plugins/",),
        examples=(str(sample_example),),
        tests=(str(sample_test),),
        shared_pipelines=shared_pipelines,
    )

    manifest_file = domain_root / "manifest.json"
    manifest_file.write_text(
        json.dumps(
            {
                "domain": manifest.domain,
                "input_types": list(manifest.input_types),
                "tags": list(manifest.tags),
                "compilers": list(manifest.compilers),
                "patterns": list(manifest.patterns),
                "templates": list(manifest.templates),
                "plugins": list(manifest.plugins),
                "examples": list(manifest.examples),
                "tests": list(manifest.tests),
                "shared_pipelines": list(manifest.shared_pipelines),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    return manifest
