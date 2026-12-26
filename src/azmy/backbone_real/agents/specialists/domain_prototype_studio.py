from __future__ import annotations

import html
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable
from urllib.parse import quote_plus
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class PrototypeSearchQuery:
    domain_name: str
    keywords: tuple[str, ...] = field(default_factory=tuple)
    max_results: int = 5
    timeout_sec: float = 8.0
    user_agent: str = "BackbonePrototypeSearcher/1.0"


@dataclass(frozen=True)
class DiscoveredPrototype:
    prototype_id: str
    domain_name: str
    title: str
    summary: str
    source_url: str = ""
    score: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class PrototypeBuildRequest:
    domain_name: str
    prototype_title: str | None = None
    reference_prototypes: tuple[DiscoveredPrototype, ...] = field(default_factory=tuple)
    custom_capabilities: tuple[str, ...] = field(default_factory=tuple)
    custom_fields: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class BuiltPrototypeModel:
    prototype_id: str
    domain_name: str
    title: str
    summary: str
    sample_inputs: dict[str, Any]
    expected_outputs: dict[str, Any]
    workflow_steps: tuple[str, ...]
    reference_ids: tuple[str, ...] = field(default_factory=tuple)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class PrototypeTemplateChoice:
    save_as_template: bool = False
    template_name: str | None = None
    template_dir: str | None = None
    tags: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class PrototypeSaveOutcome:
    status: str  # "saved_as_template" | "not_saved" | "cancelled"
    decision: str  # "SAVE_PROTOTYPE_TEMPLATE" | "SKIP_TEMPLATE_SAVE" | "CANCEL_SAVE"
    saved: bool
    prototype: BuiltPrototypeModel
    template_path: str | None = None
    reason: str = ""


class DomainPrototypeStudio:
    """Searches prototype models for a domain, builds domain prototypes, and lets user save as template."""

    KNOWN_DOMAINS: tuple[str, ...] = (
        "library_forge",
        "niche_growth",
        "multi_user_social",
        "social_engagement",
        "reverse_engineering",
        "logic_gates",
        "body_chemistry",
        "medical_health",
        "education",
        "commercial_marketing",
        "environmental",
        "sports",
        "arts",
        "defense",
        "content_studio",
        "video_script_studio",
        "prompt_studio",
        "audit_release",
    )

    _TAG_RE = re.compile(r"<[^>]+>")

    def __init__(
        self,
        fetcher: Callable[[str, float, str], str] | None = None,
        registered_domains: list[str] | None = None,
    ) -> None:
        self._fetcher = fetcher or self._default_http_fetch
        initial = list(self.KNOWN_DOMAINS)
        if registered_domains:
            for d in registered_domains:
                norm = self.normalize_domain(d)
                if norm not in initial:
                    initial.append(norm)
        self._domains: list[str] = initial

    @staticmethod
    def _default_http_fetch(url: str, timeout_sec: float, user_agent: str) -> str:
        req = Request(url, headers={"User-Agent": user_agent})
        with urlopen(req, timeout=timeout_sec) as resp:  # nosec B310
            return resp.read().decode("utf-8", errors="replace")

    @staticmethod
    def normalize_domain(domain_name: str) -> str:
        cleaned = " ".join(domain_name.strip().lower().replace("-", "_").split())
        slug = re.sub(r"[^a-z0-9_\u0600-\u06ff]+", "_", cleaned).strip("_")
        if not slug:
            raise ValueError("domain_name cannot be empty")
        return slug

    @staticmethod
    def _slugify(text: str) -> str:
        slug = re.sub(r"[^a-zA-Z0-9_\u0600-\u06ff]+", "_", text.strip().lower()).strip("_")
        return slug or "prototype_model"

    def register_domain(self, domain_name: str) -> str:
        norm = self.normalize_domain(domain_name)
        if norm not in self._domains:
            self._domains.append(norm)
        return norm

    def list_supported_domains(self) -> tuple[str, ...]:
        return tuple(self._domains)

    def _extract_snippets(self, raw_html: str) -> list[str]:
        cleaned = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw_html, flags=re.S | re.I)
        out: list[str] = []
        for raw_line in cleaned.splitlines():
            plain = html.unescape(self._TAG_RE.sub(" ", raw_line))
            norm = " ".join(plain.split()).strip()
            if norm:
                out.append(norm)
        return out

    def search_prototypes(self, query: PrototypeSearchQuery) -> tuple[DiscoveredPrototype, ...]:
        domain = self.register_domain(query.domain_name)
        if query.max_results < 1:
            raise ValueError("query.max_results must be at least 1")

        kw_part = " ".join(k.strip() for k in query.keywords if k and k.strip())
        search_terms = f"{domain.replace('_', ' ')} prototype sample model {kw_part}".strip()
        endpoint = f"https://duckduckgo.com/html/?q={quote_plus(search_terms)}"

        raw_html = self._fetcher(endpoint, query.timeout_sec, query.user_agent)
        snippets = self._extract_snippets(raw_html)

        results: list[DiscoveredPrototype] = []
        for idx, text in enumerate(snippets, start=1):
            if len(results) >= query.max_results:
                break
            results.append(
                DiscoveredPrototype(
                    prototype_id=f"proto_{domain}_{idx:02d}",
                    domain_name=domain,
                    title=text[:120],
                    summary=f"Prototype reference for domain '{domain}'",
                    source_url=endpoint,
                    score=round(max(0.1, 1.0 - (idx - 1) * 0.1), 2),
                )
            )
        return tuple(results)

    def build_prototype(self, request: PrototypeBuildRequest) -> BuiltPrototypeModel:
        domain = self.register_domain(request.domain_name)
        title = (
            " ".join(request.prototype_title.split()).strip()
            if request.prototype_title and request.prototype_title.strip()
            else f"{domain} Prototype Model"
        )
        ref_ids = tuple(p.prototype_id for p in request.reference_prototypes)
        ref_titles = [p.title for p in request.reference_prototypes]

        capabilities = list(request.custom_capabilities)
        if not capabilities:
            capabilities = [
                f"Validate {domain} input contract",
                f"Execute {domain} prototype workflow",
                f"Emit structured {domain} sample output",
            ]

        sample_inputs: dict[str, Any] = {
            "domain": domain,
            "mode": "prototype_simulation",
            "capabilities": capabilities,
            "references": ref_titles,
        }
        if request.custom_fields:
            sample_inputs["custom_fields"] = dict(request.custom_fields)

        expected_outputs: dict[str, Any] = {
            "domain": domain,
            "prototype_title": title,
            "status": "prototype_ready",
            "verified_steps": len(capabilities) + 1,
        }

        steps = tuple(
            [
                f"Load reference prototypes ({len(ref_ids)}) for '{domain}'",
                *[f"Step: {cap}" for cap in capabilities],
                "Verify prototype output structure",
            ]
        )

        summary_parts = [f"Prototype model for domain '{domain}'"]
        if ref_ids:
            summary_parts.append(f"informed by {len(ref_ids)} searched prototype(s)")

        return BuiltPrototypeModel(
            prototype_id=f"built_{self._slugify(domain)}_{self._slugify(title)[:24]}",
            domain_name=domain,
            title=title,
            summary=" — ".join(summary_parts),
            sample_inputs=sample_inputs,
            expected_outputs=expected_outputs,
            workflow_steps=steps,
            reference_ids=ref_ids,
            metadata=dict(request.metadata),
        )

    def build_all_domains_prototypes(
        self, extra_domains: tuple[str, ...] = ()
    ) -> dict[str, BuiltPrototypeModel]:
        for d in extra_domains:
            self.register_domain(d)
        models: dict[str, BuiltPrototypeModel] = {}
        for d in self.list_supported_domains():
            models[d] = self.build_prototype(PrototypeBuildRequest(domain_name=d))
        return models

    def decide_template_persistence(
        self,
        prototype: BuiltPrototypeModel,
        choice: PrototypeTemplateChoice,
    ) -> PrototypeSaveOutcome:
        if not choice.save_as_template:
            return PrototypeSaveOutcome(
                status="not_saved",
                decision="SKIP_TEMPLATE_SAVE",
                saved=False,
                prototype=prototype,
                template_path=None,
                reason="User chose not to save prototype as a template.",
            )

        if choice.template_dir is None or not str(choice.template_dir).strip():
            return PrototypeSaveOutcome(
                status="cancelled",
                decision="CANCEL_SAVE",
                saved=False,
                prototype=prototype,
                template_path=None,
                reason="User chose to save template but provided no template_dir.",
            )

        tpl_title = (
            " ".join(choice.template_name.split()).strip()
            if choice.template_name and choice.template_name.strip()
            else f"{prototype.title} Template"
        )
        out_dir = Path(str(choice.template_dir).strip()).expanduser()
        out_dir.mkdir(parents=True, exist_ok=True)
        out_file = out_dir / f"{self._slugify(tpl_title)}.prototype_template.json"

        payload = {
            "template_name": tpl_title,
            "domain_name": prototype.domain_name,
            "prototype_id": prototype.prototype_id,
            "prototype_title": prototype.title,
            "summary": prototype.summary,
            "sample_inputs": prototype.sample_inputs,
            "expected_outputs": prototype.expected_outputs,
            "workflow_steps": list(prototype.workflow_steps),
            "reference_ids": list(prototype.reference_ids),
            "tags": list(choice.tags),
        }
        out_file.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        return PrototypeSaveOutcome(
            status="saved_as_template",
            decision="SAVE_PROTOTYPE_TEMPLATE",
            saved=True,
            prototype=prototype,
            template_path=str(out_file),
            reason="Prototype model saved as reusable template per user choice.",
        )
