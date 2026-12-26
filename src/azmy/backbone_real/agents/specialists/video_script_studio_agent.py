from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re
from typing import Any, Callable


@dataclass(frozen=True)
class VideoSourceRequest:
    source: str
    source_type: str = "auto"  # "text" | "file" | "pdf" | "image" | "auto"
    title: str = "Video Storyboard"
    seconds_per_scene: int = 6
    max_scenes: int = 8
    aspect_ratio: str = "9:16"
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class SceneSpec:
    scene_number: int
    heading: str
    narration: str
    visual_prompt: str
    duration_sec: int


@dataclass(frozen=True)
class StoryboardCheck:
    code: str
    severity: str
    message: str


@dataclass(frozen=True)
class VideoProductionPlan:
    status: str
    decision: str
    resolved_source_type: str
    aspect_ratio: str
    total_duration_sec: int
    script_text: str
    scenes: tuple[SceneSpec, ...] = field(default_factory=tuple)
    checks: tuple[StoryboardCheck, ...] = field(default_factory=tuple)


class IngestScriptGatePattern:
    """Reusable Ingest -> Script -> StoryboardGate pattern for multi-source video scripting."""

    IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg", ".webp", ".bmp")

    def __init__(self, pdf_extractor: Callable[[Path], str] | None = None) -> None:
        self.pdf_extractor = pdf_extractor

    def resolve_source_type(self, source: str, declared_type: str) -> str:
        if declared_type != "auto":
            return declared_type.lower().strip()
        p = Path(source)
        suffix = p.suffix.lower()
        if p.exists() and p.is_file():
            if suffix == ".pdf":
                return "pdf"
            if suffix in self.IMAGE_SUFFIXES:
                return "image"
            return "file"
        if suffix == ".pdf":
            return "pdf"
        if suffix in self.IMAGE_SUFFIXES:
            return "image"
        if "/" in source or "\\" in source or suffix in (".txt", ".md", ".json", ".csv"):
            return "file"
        return "text"

    def ingest(self, req: VideoSourceRequest) -> tuple[str, str, list[StoryboardCheck]]:
        checks: list[StoryboardCheck] = []
        src = req.source.strip()
        stype = self.resolve_source_type(src, req.source_type)

        if stype == "text":
            return " ".join(src.split()), stype, checks

        p = Path(src)
        if not p.exists() or not p.is_file():
            raise FileNotFoundError(f"Source file does not exist: {p}")

        if stype == "image":
            stem_label = p.stem.replace("_", " ").replace("-", " ").strip() or "visual asset"
            size_kb = max(1, p.stat().st_size // 1024)
            checks.append(
                StoryboardCheck(
                    code="IMAGE_DERIVED_SCRIPT",
                    severity="warning",
                    message=f"Script derived from image metadata/filename ({p.name}, {size_kb} KB).",
                )
            )
            return f"Visual scene based on image {stem_label} ({p.name}).", stype, checks

        if stype == "pdf":
            if self.pdf_extractor is not None:
                extracted = self.pdf_extractor(p).strip()
                if not extracted:
                    raise ValueError(f"PDF yielded empty text content: {p}")
                return " ".join(extracted.split()), stype, checks

            raw_bytes = p.read_bytes()
            if not raw_bytes.startswith(b"%PDF"):
                raise ValueError(f"Invalid PDF header in file: {p}")
            # Fallback plain-text extraction for simple uncompressed PDF streams without external libs
            printable = re.findall(rb"[A-Za-z0-9 .,:;!?()\\-]{4,}", raw_bytes)
            cleaned_chunks = [
                chunk.decode("utf-8", errors="ignore").strip()
                for chunk in printable
                if not chunk.startswith((b"%PDF", b"obj", b"endobj", b"stream", b"endstream"))
            ]
            extracted_fallback = " ".join(cleaned_chunks).strip()
            if not extracted_fallback:
                raise ValueError(f"Unable to extract readable text from PDF without extractor: {p}")
            checks.append(
                StoryboardCheck(
                    code="PDF_FALLBACK_EXTRACTION",
                    severity="warning",
                    message="Used lightweight built-in PDF text fallback without external PDF parser.",
                )
            )
            return " ".join(extracted_fallback.split()), stype, checks

        content = p.read_text(encoding="utf-8", errors="replace").strip()
        if not content:
            raise ValueError(f"Source text file is empty: {p}")
        return " ".join(content.split()), "file", checks

    def build_script(
        self,
        title: str,
        ingested_text: str,
        stype: str,
        seconds_per_scene: int,
        aspect_ratio: str = "9:16",
    ) -> tuple[str, list[SceneSpec]]:
        raw_parts = [
            seg.strip()
            for seg in re.split(r"(?<=[.!؟\n])\s+", ingested_text)
            if seg.strip()
        ]
        if not raw_parts:
            raw_parts = [ingested_text.strip()]

        clean_title = title.strip()
        clean_ratio = aspect_ratio.strip() or "9:16"
        scenes: list[SceneSpec] = []
        script_lines: list[str] = [f"# {clean_title} ({stype.upper()})"]

        for idx, part in enumerate(raw_parts, start=1):
            heading = f"Scene {idx:02d}"
            narration = part
            visual_prompt = f"Aspect {clean_ratio}, {clean_title}, illustrating: {part[:120]}"
            scenes.append(
                SceneSpec(
                    scene_number=idx,
                    heading=heading,
                    narration=narration,
                    visual_prompt=visual_prompt,
                    duration_sec=seconds_per_scene,
                )
            )
            script_lines.append(f"[{heading} | {seconds_per_scene}s] {narration}")

        return "\n".join(script_lines), scenes

    def gate(
        self,
        scenes: list[SceneSpec],
        max_scenes: int,
        existing_checks: list[StoryboardCheck],
    ) -> tuple[str, str, list[StoryboardCheck]]:
        checks = list(existing_checks)
        if not scenes:
            raise ValueError("Cannot generate storyboard with zero scenes")

        if len(scenes) > max_scenes:
            checks.append(
                StoryboardCheck(
                    code="MAX_SCENES_EXCEEDED",
                    severity="blocking",
                    message=f"Generated {len(scenes)} scenes exceeds max_scenes ({max_scenes}).",
                )
            )

        if any(not s.narration.strip() for s in scenes):
            checks.append(
                StoryboardCheck(
                    code="EMPTY_SCENE_NARRATION",
                    severity="blocking",
                    message="One or more scenes have empty narration.",
                )
            )

        if any(c.severity == "blocking" for c in checks):
            return ("blocked", "HOLD_PRODUCTION", checks)
        if checks:
            return ("needs_review", "REVIEW_SCENES", checks)
        return ("ready", "APPROVE_STORYBOARD", checks)


class VideoScriptStudioAgent:
    """Standalone specialist agent creating video scripts and storyboards from text, files, PDFs, and images."""

    name: str = "video_script_studio_agent"

    def __init__(self, pattern: IngestScriptGatePattern | None = None) -> None:
        self.pattern = pattern or IngestScriptGatePattern()

    def run(self, request: VideoSourceRequest | str) -> VideoProductionPlan:
        req = VideoSourceRequest(source=request) if isinstance(request, str) else request
        if not req.source or not req.source.strip():
            raise ValueError("source cannot be empty")
        if not req.title or not req.title.strip():
            raise ValueError("title cannot be empty")
        if req.seconds_per_scene < 1:
            raise ValueError("seconds_per_scene must be at least 1")
        if req.max_scenes < 1:
            raise ValueError("max_scenes must be at least 1")

        ingested_text, stype, ingest_checks = self.pattern.ingest(req)
        script_text, scenes = self.pattern.build_script(
            title=req.title,
            ingested_text=ingested_text,
            stype=stype,
            seconds_per_scene=req.seconds_per_scene,
            aspect_ratio=req.aspect_ratio,
        )
        status, decision, final_checks = self.pattern.gate(
            scenes=scenes,
            max_scenes=req.max_scenes,
            existing_checks=ingest_checks,
        )
        total_duration = sum(s.duration_sec for s in scenes)

        return VideoProductionPlan(
            status=status,
            decision=decision,
            resolved_source_type=stype,
            aspect_ratio=req.aspect_ratio,
            total_duration_sec=total_duration,
            script_text=script_text,
            scenes=tuple(scenes),
            checks=tuple(final_checks),
        )
