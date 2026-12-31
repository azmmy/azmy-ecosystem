from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class ProjectStructureSpec:
    project_name: str
    domain_name: str
    directories: tuple[str, ...] = field(default_factory=tuple)
    files: dict[str, str] = field(default_factory=dict)
    plan_steps: tuple[str, ...] = field(default_factory=tuple)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class SaveTemplateRequest:
    template_name: str
    project_spec: ProjectStructureSpec
    storage_dir: str | None = None
    include_directories: bool = True
    include_files: bool = True
    include_plan_steps: bool = True
    tags: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class ProjectTemplateBlueprint:
    template_name: str
    domain_name: str
    selected_sections: tuple[str, ...]
    directories: tuple[str, ...]
    files: dict[str, str]
    plan_steps: tuple[str, ...]
    tags: tuple[str, ...] = field(default_factory=tuple)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TemplateSaveResult:
    status: str  # "saved" | "cancelled"
    decision: str  # "TEMPLATE_SAVED" | "CANCEL_SAVE"
    cancelled: bool
    template_path: str | None = None
    blueprint: ProjectTemplateBlueprint | None = None
    reason: str = ""


@dataclass(frozen=True)
class PlanInstantiationRequest:
    new_plan_name: str
    template_path: str | None = None
    blueprint: ProjectTemplateBlueprint | None = None
    target_dir: str | None = None
    overrides: dict[str, str] = field(default_factory=dict)
    materialize_on_disk: bool = True


@dataclass(frozen=True)
class PlanInstantiationResult:
    status: str  # "instantiated" | "cancelled"
    decision: str  # "PLAN_CREATED_FROM_TEMPLATE" | "CANCEL_INSTANTIATION"
    cancelled: bool
    new_plan_name: str
    resolved_directories: tuple[str, ...] = field(default_factory=tuple)
    resolved_files: dict[str, str] = field(default_factory=dict)
    resolved_plan_steps: tuple[str, ...] = field(default_factory=tuple)
    target_dir: str | None = None
    reason: str = ""


class ProjectTemplateStudio:
    """Captures project structures as user-selected templates and reuses them in new plans."""

    @staticmethod
    def _sanitize_slug(name: str) -> str:
        cleaned = "".join(
            ch if (ch.isalnum() or ch in ("-", "_")) else "_"
            for ch in name.strip().lower()
        ).strip("_")
        return cleaned or "project_template"

    @staticmethod
    def _apply_placeholders(text: str, mapping: dict[str, str]) -> str:
        rendered = text
        for key, val in mapping.items():
            rendered = rendered.replace(f"{{{{{key}}}}}", val)
        return rendered

    def save_as_template(self, request: SaveTemplateRequest) -> TemplateSaveResult:
        if not request.template_name or not request.template_name.strip():
            raise ValueError("template_name cannot be empty")
        if not request.project_spec.project_name or not request.project_spec.project_name.strip():
            raise ValueError("project_spec.project_name cannot be empty")
        if not request.project_spec.domain_name or not request.project_spec.domain_name.strip():
            raise ValueError("project_spec.domain_name cannot be empty")

        if request.storage_dir is None or not str(request.storage_dir).strip():
            return TemplateSaveResult(
                status="cancelled",
                decision="CANCEL_SAVE",
                cancelled=True,
                reason="Missing user storage_dir for saving project template.",
            )

        selected: list[str] = []
        dirs: tuple[str, ...] = ()
        files: dict[str, str] = {}
        steps: tuple[str, ...] = ()

        if request.include_directories:
            selected.append("directories")
            dirs = tuple(
                d.strip().strip("/")
                for d in request.project_spec.directories
                if d and d.strip()
            )
        if request.include_files:
            selected.append("files")
            files = {
                k.strip().lstrip("/"): v
                for k, v in request.project_spec.files.items()
                if k and k.strip()
            }
        if request.include_plan_steps:
            selected.append("plan_steps")
            steps = tuple(
                " ".join(s.split()).strip()
                for s in request.project_spec.plan_steps
                if s and s.strip()
            )

        if not selected:
            return TemplateSaveResult(
                status="cancelled",
                decision="CANCEL_SAVE",
                cancelled=True,
                reason="User selected zero structure sections to include in template.",
            )

        blueprint = ProjectTemplateBlueprint(
            template_name=" ".join(request.template_name.split()).strip(),
            domain_name=" ".join(request.project_spec.domain_name.split()).strip().lower(),
            selected_sections=tuple(selected),
            directories=dirs,
            files=files,
            plan_steps=steps,
            tags=tuple(t.strip() for t in request.tags if t and t.strip()),
            metadata=dict(request.project_spec.metadata),
        )

        out_dir = Path(str(request.storage_dir).strip()).expanduser()
        if out_dir.exists() and not out_dir.is_dir():
            return TemplateSaveResult(
                status="cancelled",
                decision="CANCEL_SAVE",
                cancelled=True,
                reason=f"storage_dir is not a directory: {out_dir}",
            )
        out_dir.mkdir(parents=True, exist_ok=True)

        tpl_file = out_dir / f"{self._sanitize_slug(blueprint.template_name)}.template.json"
        payload = {
            "template_name": blueprint.template_name,
            "domain_name": blueprint.domain_name,
            "selected_sections": list(blueprint.selected_sections),
            "directories": list(blueprint.directories),
            "files": blueprint.files,
            "plan_steps": list(blueprint.plan_steps),
            "tags": list(blueprint.tags),
            "metadata": blueprint.metadata,
        }
        tpl_file.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        return TemplateSaveResult(
            status="saved",
            decision="TEMPLATE_SAVED",
            cancelled=False,
            template_path=str(tpl_file),
            blueprint=blueprint,
            reason="Project structure saved as reusable template.",
        )

    def load_template(self, template_path: str) -> ProjectTemplateBlueprint:
        path = Path(template_path).expanduser()
        if not path.is_file():
            raise FileNotFoundError(f"Template file not found: {path}")
        raw = json.loads(path.read_text(encoding="utf-8"))
        return ProjectTemplateBlueprint(
            template_name=str(raw["template_name"]),
            domain_name=str(raw["domain_name"]),
            selected_sections=tuple(raw.get("selected_sections", ())),
            directories=tuple(raw.get("directories", ())),
            files=dict(raw.get("files", {})),
            plan_steps=tuple(raw.get("plan_steps", ())),
            tags=tuple(raw.get("tags", ())),
            metadata=dict(raw.get("metadata", {})),
        )

    def instantiate_plan(
        self, request: PlanInstantiationRequest
    ) -> PlanInstantiationResult:
        if not request.new_plan_name or not request.new_plan_name.strip():
            raise ValueError("new_plan_name cannot be empty")

        bp = request.blueprint
        if bp is None and request.template_path:
            bp = self.load_template(request.template_path)
        if bp is None:
            return PlanInstantiationResult(
                status="cancelled",
                decision="CANCEL_INSTANTIATION",
                cancelled=True,
                new_plan_name=request.new_plan_name.strip(),
                reason="Neither blueprint nor template_path was provided.",
            )

        plan_name = " ".join(request.new_plan_name.split()).strip()
        tokens = {"PLAN_NAME": plan_name, "DOMAIN_NAME": bp.domain_name}
        tokens.update({str(k): str(v) for k, v in request.overrides.items()})

        resolved_dirs = tuple(
            self._apply_placeholders(d, tokens) for d in bp.directories
        )
        resolved_files = {
            self._apply_placeholders(rel_path, tokens): self._apply_placeholders(
                content, tokens
            )
            for rel_path, content in bp.files.items()
        }
        resolved_steps = tuple(
            self._apply_placeholders(step, tokens) for step in bp.plan_steps
        )

        if request.materialize_on_disk:
            if request.target_dir is None or not str(request.target_dir).strip():
                return PlanInstantiationResult(
                    status="cancelled",
                    decision="CANCEL_INSTANTIATION",
                    cancelled=True,
                    new_plan_name=plan_name,
                    reason="target_dir is required when materialize_on_disk is True.",
                )
            base_dir = Path(str(request.target_dir).strip()).expanduser()
            base_dir.mkdir(parents=True, exist_ok=True)
            for rel_dir in resolved_dirs:
                (base_dir / rel_dir).mkdir(parents=True, exist_ok=True)
            for rel_file, content in resolved_files.items():
                dest = base_dir / rel_file
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(content, encoding="utf-8")

        return PlanInstantiationResult(
            status="instantiated",
            decision="PLAN_CREATED_FROM_TEMPLATE",
            cancelled=False,
            new_plan_name=plan_name,
            resolved_directories=resolved_dirs,
            resolved_files=resolved_files,
            resolved_plan_steps=resolved_steps,
            target_dir=str(request.target_dir).strip() if request.target_dir else None,
            reason="New plan instantiated from saved project template.",
        )


def export_template_arabic_bundle(template_data: dict, output_dir: str | Path) -> dict[str, Path]:
    """يولّد بطاقة PNG عربية وتقريرين نصيين (.txt و .md) لملف القالب."""
    try:
        from backbone_agents.agents.specialists.task_image_output_viewer import (
    render_arabic_card_png,
    write_readable_reports,
)
    except ModuleNotFoundError:
        from azmy.backbone_real.agents.specialists.task_image_output_viewer import (
    render_arabic_card_png,
    write_readable_reports,
)

    out = Path(output_dir)
    title = str(template_data.get("name") or "قالب مشروع")
    desc = str(template_data.get("description") or "")
    dirs = ", ".join(template_data.get("directories") or ())
    files = ", ".join(template_data.get("files") or ())
    steps = " -> ".join(template_data.get("plan_steps") or ())

    lines = [
        f"الوصف: {desc}",
        f"المجلدات: {dirs}",
        f"الملفات: {files}",
        f"الخطوات: {steps}",
        f"المسار: {out}",
    ]
    png_file = render_arabic_card_png(out / "simple_template_card.png", title, lines)
    txt_file, md_file = write_readable_reports(out, title, lines)
    return {"png": png_file, "txt": txt_file, "md": md_file}
