from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class LibraryBuildBrief:
    library_name: str
    domain_name: str
    description: str
    seed_entries: tuple[str, ...] = field(default_factory=tuple)
    min_entries: int = 1
    populate_mode: str = "structured_entries"  # "structured_entries" | "reference_index" | "playbook_pack"
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class LibraryCheck:
    code: str
    severity: str
    message: str


@dataclass(frozen=True)
class PopulatedLibraryPackage:
    status: str
    decision: str
    domain_name: str
    populate_mode: str
    populated_entries: tuple[str, ...]
    entry_count: int
    library_manifest: str
    checks: tuple[LibraryCheck, ...] = field(default_factory=tuple)


class SpecPopulateLibraryGatePattern:
    """Reusable SpecParse -> ContentPopulate -> LibraryGate pattern for any domain library."""

    SUPPORTED_MODES = ("structured_entries", "reference_index", "playbook_pack")

    def normalize_mode(self, mode: str) -> str:
        norm = mode.strip().lower().replace("-", "_").replace(" ", "_")
        if norm not in self.SUPPORTED_MODES:
            raise ValueError(
                f"Unsupported populate_mode '{mode}'. Expected one of {self.SUPPORTED_MODES}."
            )
        return norm

    def populate_content(
        self, brief: LibraryBuildBrief, mode: str
    ) -> tuple[tuple[str, ...], str, list[LibraryCheck]]:
        checks: list[LibraryCheck] = []
        lib_name = " ".join(brief.library_name.split()).strip()
        domain = " ".join(brief.domain_name.split()).strip().lower()
        desc = " ".join(brief.description.split()).strip()

        if brief.min_entries < 1:
            raise ValueError("min_entries must be at least 1")

        clean_seeds = [
            " ".join(item.split()).strip()
            for item in brief.seed_entries
            if item and item.strip()
        ]

        populated: list[str] = []
        if clean_seeds:
            for idx, item in enumerate(clean_seeds, start=1):
                populated.append(f"[{domain}:{mode}] #{idx:02d} {item}")
        else:
            # Derive initial structured entries from description clauses if explicit seeds were not passed
            clauses = [
                part.strip(" .،؛-")
                for part in desc.replace("،", ",").replace("؛", ",").split(",")
                if part.strip(" .،؛-")
            ]
            if clauses:
                for idx, clause in enumerate(clauses, start=1):
                    populated.append(f"[{domain}:{mode}] #{idx:02d} {clause}")

        if len(populated) < brief.min_entries:
            checks.append(
                LibraryCheck(
                    code="INSUFFICIENT_POPULATED_CONTENT",
                    severity="blocking",
                    message=(
                        f"Populated entry count ({len(populated)}) is below min_entries ({brief.min_entries})."
                    ),
                )
            )

        if len(desc) < 12:
            checks.append(
                LibraryCheck(
                    code="THIN_LIBRARY_DESCRIPTION",
                    severity="warning",
                    message="Library description is very short; richer domain scope improves content quality.",
                )
            )

        manifest = (
            f"Library={lib_name} | Domain={domain} | Mode={mode} | "
            f"Entries={len(populated)}/{brief.min_entries} | Desc={desc}"
        )
        return tuple(populated), manifest, checks

    def gate(
        self, checks: list[LibraryCheck]
    ) -> tuple[str, str, list[LibraryCheck]]:
        items = list(checks)
        if any(c.severity == "blocking" for c in items):
            return ("blocked", "HOLD_LIBRARY", items)
        if items:
            return ("needs_review", "ENRICH_LIBRARY", items)
        return ("ready", "APPROVE_LIBRARY", items)


class LibraryForgeDomainAgent:
    """Standalone specialist agent for building domain libraries from description and populating content."""

    name: str = "library_forge_domain_agent"

    def __init__(
        self, pattern: SpecPopulateLibraryGatePattern | None = None
    ) -> None:
        self.pattern = pattern or SpecPopulateLibraryGatePattern()

    def run(self, brief: LibraryBuildBrief) -> PopulatedLibraryPackage:
        if not brief.library_name or not brief.library_name.strip():
            raise ValueError("library_name cannot be empty")
        if not brief.domain_name or not brief.domain_name.strip():
            raise ValueError("domain_name cannot be empty")
        if not brief.description or not brief.description.strip():
            raise ValueError("description cannot be empty")

        mode = self.pattern.normalize_mode(brief.populate_mode)
        populated, manifest, raw_checks = self.pattern.populate_content(brief, mode)
        status, decision, all_checks = self.pattern.gate(raw_checks)

        return PopulatedLibraryPackage(
            status=status,
            decision=decision,
            domain_name=brief.domain_name.strip().lower(),
            populate_mode=mode,
            populated_entries=populated,
            entry_count=len(populated),
            library_manifest=manifest,
            checks=tuple(all_checks),
        )
