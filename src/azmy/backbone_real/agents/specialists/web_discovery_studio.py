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
class WebSearchQuery:
    topic: str
    category: str = "all"  # "all" | "plugins" | "templates" | "in_demand_domains"
    max_results: int = 6
    timeout_sec: float = 8.0
    user_agent: str = "BackboneWebDiscovery/1.0"


@dataclass(frozen=True)
class DiscoveredAddition:
    candidate_id: str
    title: str
    category: str  # "plugins" | "templates" | "in_demand_domains"
    summary: str
    source_url: str = ""
    score: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class UserSelectionDecision:
    selected_ids: tuple[str, ...] = field(default_factory=tuple)
    install_selected: bool = False
    log_selected_to_journal: bool = False
    install_dir: str | None = None
    journal_path: str | None = None


@dataclass(frozen=True)
class WebDiscoveryExecutionResult:
    status: str  # "completed" | "cancelled"
    decision: str  # "DISCOVERY_PROCESSED" | "CANCEL_DISCOVERY"
    cancelled: bool
    candidates: tuple[DiscoveredAddition, ...]
    selected_candidates: tuple[DiscoveredAddition, ...]
    installed_paths: tuple[str, ...] = field(default_factory=tuple)
    journal_recorded: bool = False
    reason: str = ""


class WebDiscoveryStudio:
    """Searches web sources for plugins, templates, and in-demand work domains with user choice."""

    SUPPORTED_CATEGORIES = ("all", "plugins", "templates", "in_demand_domains")
    ADDITION_CATEGORIES = ("plugins", "templates", "in_demand_domains")
    _TAG_RE = re.compile(r"<[^>]+>")

    def __init__(
        self,
        fetcher: Callable[[str, float, str], str] | None = None,
    ) -> None:
        self._fetcher = fetcher or self._default_http_fetch

    @staticmethod
    def _default_http_fetch(url: str, timeout_sec: float, user_agent: str) -> str:
        req = Request(url, headers={"User-Agent": user_agent})
        with urlopen(req, timeout=timeout_sec) as resp:  # nosec B310
            return resp.read().decode("utf-8", errors="replace")

    def normalize_category(self, category: str) -> str:
        norm = category.strip().lower().replace("-", "_").replace(" ", "_")
        if norm not in self.SUPPORTED_CATEGORIES:
            raise ValueError(
                f"Unsupported category '{category}'. Expected one of {self.SUPPORTED_CATEGORIES}."
            )
        return norm

    @staticmethod
    def _infer_addition_category(text: str, requested_category: str) -> str:
        if requested_category in ("plugins", "templates", "in_demand_domains"):
            return requested_category
        low = text.lower()
        if any(tok in low for tok in ("plugin", "add-on", "addon", "extension", "بلاجنج", "إضافة")):
            return "plugins"
        if any(tok in low for tok in ("template", "starter", "blueprint", "تمبلت", "قالب")):
            return "templates"
        return "in_demand_domains"

    def _extract_snippets(self, raw_html: str) -> list[str]:
        cleaned = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw_html, flags=re.S | re.I)
        snippets: list[str] = []
        for raw_line in cleaned.splitlines():
            plain = html.unescape(self._TAG_RE.sub(" ", raw_line))
            norm = " ".join(plain.split()).strip()
            if norm:
                snippets.append(norm)
        return snippets

    def search_web(self, query: WebSearchQuery) -> tuple[DiscoveredAddition, ...]:
        if not query.topic or not query.topic.strip():
            raise ValueError("query.topic cannot be empty")
        if query.max_results < 1:
            raise ValueError("query.max_results must be at least 1")

        cat = self.normalize_category(query.category)
        clean_topic = " ".join(query.topic.split()).strip()
        encoded = quote_plus(f"{clean_topic} {cat if cat != 'all' else 'plugins templates demand'}")
        endpoint = f"https://duckduckgo.com/html/?q={encoded}"

        raw_html = self._fetcher(endpoint, query.timeout_sec, query.user_agent)
        snippets = self._extract_snippets(raw_html)

        items: list[DiscoveredAddition] = []
        for idx, text in enumerate(snippets, start=1):
            if len(items) >= query.max_results:
                break
            resolved_cat = self._infer_addition_category(text, cat)
            cid = f"cand_{idx:02d}_{resolved_cat[:6]}"
            items.append(
                DiscoveredAddition(
                    candidate_id=cid,
                    title=text[:120],
                    category=resolved_cat,
                    summary=f"Web result for '{clean_topic}' ({resolved_cat})",
                    source_url=endpoint,
                    score=round(max(0.1, 1.0 - (idx - 1) * 0.1), 2),
                )
            )
        return tuple(items)

    def apply_user_choice(
        self,
        candidates: tuple[DiscoveredAddition, ...],
        choice: UserSelectionDecision,
    ) -> WebDiscoveryExecutionResult:
        if not choice.selected_ids:
            return WebDiscoveryExecutionResult(
                status="cancelled",
                decision="CANCEL_DISCOVERY",
                cancelled=True,
                candidates=candidates,
                selected_candidates=(),
                reason="User selected no discovered additions for installation or logging.",
            )

        selected_set = set(choice.selected_ids)
        chosen = tuple(c for c in candidates if c.candidate_id in selected_set)
        if not chosen:
            return WebDiscoveryExecutionResult(
                status="cancelled",
                decision="CANCEL_DISCOVERY",
                cancelled=True,
                candidates=candidates,
                selected_candidates=(),
                reason="None of the requested candidate_ids matched discovered items.",
            )

        installed: list[str] = []
        if choice.install_selected:
            if choice.install_dir is None or not str(choice.install_dir).strip():
                return WebDiscoveryExecutionResult(
                    status="cancelled",
                    decision="CANCEL_DISCOVERY",
                    cancelled=True,
                    candidates=candidates,
                    selected_candidates=chosen,
                    reason="User requested installation but provided no install_dir.",
                )
            target_dir = Path(str(choice.install_dir).strip()).expanduser()
            target_dir.mkdir(parents=True, exist_ok=True)
            manifest_file = target_dir / "selected_additions.json"
            payload = [
                {
                    "candidate_id": item.candidate_id,
                    "title": item.title,
                    "category": item.category,
                    "summary": item.summary,
                    "source_url": item.source_url,
                    "score": item.score,
                }
                for item in chosen
            ]
            manifest_file.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            installed.append(str(manifest_file))

        recorded = False
        if choice.log_selected_to_journal:
            if choice.journal_path is None or not str(choice.journal_path).strip():
                return WebDiscoveryExecutionResult(
                    status="cancelled",
                    decision="CANCEL_DISCOVERY",
                    cancelled=True,
                    candidates=candidates,
                    selected_candidates=chosen,
                    installed_paths=tuple(installed),
                    reason="User requested journal logging but provided no journal_path.",
                )
            jpath = Path(str(choice.journal_path).strip()).expanduser()
            jpath.parent.mkdir(parents=True, exist_ok=True)
            lines = ["\n### إضافات مختارة من البحث على الويب\n"]
            for item in chosen:
                lines.append(
                    f"- [{item.category}] {item.title} (`{item.candidate_id}`) — {item.summary}\n"
                )
            with jpath.open("a", encoding="utf-8") as fh:
                fh.writelines(lines)
            recorded = True

        return WebDiscoveryExecutionResult(
            status="completed",
            decision="DISCOVERY_PROCESSED",
            cancelled=False,
            candidates=candidates,
            selected_candidates=chosen,
            installed_paths=tuple(installed),
            journal_recorded=recorded,
            reason="User choice applied to discovered web additions.",
        )
