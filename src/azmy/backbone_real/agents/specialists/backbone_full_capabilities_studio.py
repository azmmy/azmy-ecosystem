from __future__ import annotations

import base64
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class VisualPromptSpec:
    domain_name: str
    subject_title: str
    visual_style: str
    layout_direction: str
    key_elements: tuple[str, ...]
    image_prompt: str
    negative_prompt: str


@dataclass(frozen=True)
class CapabilityExecutionRequest:
    capability_name: str  # image_prompt | prototype_to_image | domain_prototype | template_save | web_discovery
    domain_name: str
    output_dir: str | None = None
    title: str = ""
    details: tuple[str, ...] = field(default_factory=tuple)
    save_as_template: bool = False
    selected_ids: tuple[str, ...] = field(default_factory=tuple)
    image_format: str = "svg"  # "svg" | "png"
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class CapabilityExecutionResult:
    status: str  # "completed" | "cancelled" | "not_saved"
    capability_name: str
    domain_name: str
    saved: bool
    artifact_path: str | None = None
    extension: str | None = None
    prompt_spec: VisualPromptSpec | None = None
    payload: dict[str, Any] = field(default_factory=dict)
    reason: str = ""


class BackboneFullCapabilitiesStudio:
    """Unifies and extends Backbone capabilities: visual prompt generation,
    prototype-to-image export, domain workflows, and template choices."""

    SUPPORTED_CAPABILITIES: tuple[str, ...] = (
        "image_prompt",
        "prototype_to_image",
        "domain_prototype",
        "template_save",
        "web_discovery",
    )

    _TINY_PNG_B64 = (
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk"
        "+A8AAQUBAScY42YAAAAASUVORK5CYII="
    )

    def __init__(self, custom_capabilities: list[str] | None = None) -> None:
        caps = list(self.SUPPORTED_CAPABILITIES)
        if custom_capabilities:
            for c in custom_capabilities:
                norm = self._slug(c)
                if norm and norm not in caps:
                    caps.append(norm)
        self._capabilities: list[str] = caps

    @staticmethod
    def _slug(value: str) -> str:
        s = re.sub(r"[^a-zA-Z0-9_\u0600-\u06ff-]+", "_", value.strip().lower()).strip("_")
        return s

    @staticmethod
    def _escape_xml(text: str) -> str:
        return (
            text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
        )

    def list_capabilities(self) -> tuple[str, ...]:
        return tuple(self._capabilities)

    def add_capability(self, capability_name: str) -> str:
        norm = self._slug(capability_name)
        if not norm:
            raise ValueError("capability_name cannot be empty")
        if norm not in self._capabilities:
            self._capabilities.append(norm)
        return norm

    def generate_visual_prompt(
        self,
        domain_name: str,
        subject_title: str,
        key_elements: tuple[str, ...] = (),
        visual_style: str = "clean structured infographic & prototype showcase",
        layout_direction: str = "RTL-aware clear hierarchy with high-contrast cards",
    ) -> VisualPromptSpec:
        domain = domain_name.strip() or "general_domain"
        title = subject_title.strip() or f"{domain} Prototype Visual"
        elements = tuple(e.strip() for e in key_elements if e and e.strip()) or (
            f"Domain overview for {domain}",
            "Core workflow stages and sample input/output",
            "Clear status and template readiness indicators",
        )
        elements_text = "; ".join(elements)
        prompt = (
            f"Create a {visual_style} illustrating '{title}' in domain '{domain}'. "
            f"Layout: {layout_direction}. Include key elements: {elements_text}. "
            f"Sharp typography, readable labels, balanced spacing, no clutter."
        )
        negative = "blurry text, garbled letters, watermarks, cluttered noise, low contrast"
        return VisualPromptSpec(
            domain_name=domain,
            subject_title=title,
            visual_style=visual_style,
            layout_direction=layout_direction,
            key_elements=elements,
            image_prompt=prompt,
            negative_prompt=negative,
        )

    def export_prototype_image(
        self,
        title: str,
        domain_name: str,
        lines: tuple[str, ...],
        output_dir: str | None,
        file_stem: str = "prototype_visual",
        image_format: str = "svg",
    ) -> tuple[bool, str | None, str, str]:
        if output_dir is None or not str(output_dir).strip():
            return False, None, "", "Cancelled: output_dir is required to save image output safely."

        fmt = image_format.strip().lower().lstrip(".")
        if fmt not in ("svg", "png"):
            return False, None, "", f"Unsupported image_format '{image_format}'; use 'svg' or 'png'."

        out_path = Path(str(output_dir).strip()).expanduser()
        out_path.mkdir(parents=True, exist_ok=True)
        safe_stem = self._slug(file_stem) or "prototype_visual"
        ext = f".{fmt}"
        target = out_path / f"{safe_stem}{ext}"

        if fmt == "svg":
            w, h = 840, 480
            y = 105
            tspans: list[str] = []
            for idx, line in enumerate(lines[:8], start=1):
                tspans.append(
                    f'<tspan x="48" y="{y}" font-size="19" fill="#e2e8f0">{idx}. {self._escape_xml(line[:92])}</tspan>'
                )
                y += 38
            svg_doc = (
                f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
                f'<rect width="100%" height="100%" rx="16" fill="#0b1120"/>'
                (
                f'<rect x="24" y="24" width="{w - 48}" height="{h - 48}" '
                'rx="12" fill="#111827" stroke="#22d3ee" stroke-width="2"/>'
            )
                (
                f'<text x="48" y="62" font-size="24" font-weight="bold" '
                f'fill="#22d3ee">{self._escape_xml(title[:75])} '
                f'[{self._escape_xml(domain_name)}]</text>'
            )
                + "".join(tspans)
                + "</svg>"
            )
            target.write_bytes(svg_doc.encode("utf-8"))
        else:
            target.write_bytes(base64.b64decode(self._TINY_PNG_B64))

        return True, str(target), ext, "Image exported to user-specified destination."

    def execute(self, req: CapabilityExecutionRequest) -> CapabilityExecutionResult:
        cap = req.capability_name.strip().lower()
        domain = req.domain_name.strip() or "general_domain"
        title = req.title.strip() or f"{domain} Prototype Model"

        if cap not in self._capabilities:
            return CapabilityExecutionResult(
                status="cancelled",
                capability_name=cap,
                domain_name=domain,
                saved=False,
                reason=f"Unsupported capability '{cap}'.",
            )

        prompt_spec = self.generate_visual_prompt(
            domain_name=domain,
            subject_title=title,
            key_elements=req.details,
        )

        if cap == "image_prompt":
            return CapabilityExecutionResult(
                status="completed",
                capability_name=cap,
                domain_name=domain,
                saved=False,
                prompt_spec=prompt_spec,
                payload={
                    "image_prompt": prompt_spec.image_prompt,
                    "negative_prompt": prompt_spec.negative_prompt,
                },
                reason="Generated structured image generation prompt describing domain and capabilities.",
            )

        if cap == "prototype_to_image":
            ok, path_str, ext, msg = self.export_prototype_image(
                title=title,
                domain_name=domain,
                lines=req.details or (prompt_spec.image_prompt,),
                output_dir=req.output_dir,
                file_stem=f"{domain}_{self._slug(title)[:24]}",
                image_format=req.image_format,
            )
            if not ok or path_str is None:
                return CapabilityExecutionResult(
                    status="cancelled",
                    capability_name=cap,
                    domain_name=domain,
                    saved=False,
                    prompt_spec=prompt_spec,
                    reason=msg,
                )
            return CapabilityExecutionResult(
                status="completed",
                capability_name=cap,
                domain_name=domain,
                saved=True,
                artifact_path=path_str,
                extension=ext,
                prompt_spec=prompt_spec,
                payload={"image_prompt": prompt_spec.image_prompt, "artifact_path": path_str},
                reason=msg,
            )

        if cap == "template_save":
            if not req.save_as_template:
                return CapabilityExecutionResult(
                    status="not_saved",
                    capability_name=cap,
                    domain_name=domain,
                    saved=False,
                    prompt_spec=prompt_spec,
                    reason="User chose not to save prototype/item as a template.",
                )
            if req.output_dir is None or not str(req.output_dir).strip():
                return CapabilityExecutionResult(
                    status="cancelled",
                    capability_name=cap,
                    domain_name=domain,
                    saved=False,
                    prompt_spec=prompt_spec,
                    reason="Cancelled: output_dir required to save template.",
                )
            out_dir = Path(str(req.output_dir).strip()).expanduser()
            out_dir.mkdir(parents=True, exist_ok=True)
            tpl_file = out_dir / f"{self._slug(title) or 'domain_template'}.template.json"
            tpl_file.write_text(
                json.dumps(
                    {
                        "domain": domain,
                        "title": title,
                        "details": list(req.details),
                        "visual_prompt": prompt_spec.image_prompt,
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
            return CapabilityExecutionResult(
                status="completed",
                capability_name=cap,
                domain_name=domain,
                saved=True,
                artifact_path=str(tpl_file),
                extension=".json",
                prompt_spec=prompt_spec,
                reason="Saved prototype/item as template per user selection.",
            )

        if cap == "web_discovery":
            if not req.selected_ids:
                return CapabilityExecutionResult(
                    status="cancelled",
                    capability_name=cap,
                    domain_name=domain,
                    saved=False,
                    prompt_spec=prompt_spec,
                    reason="Cancelled: no discovered items selected by user.",
                )
            if req.output_dir is None or not str(req.output_dir).strip():
                return CapabilityExecutionResult(
                    status="cancelled",
                    capability_name=cap,
                    domain_name=domain,
                    saved=False,
                    prompt_spec=prompt_spec,
                    reason="Cancelled: output_dir required to install/log selected discoveries.",
                )
            out_dir = Path(str(req.output_dir).strip()).expanduser()
            out_dir.mkdir(parents=True, exist_ok=True)
            rec_file = out_dir / f"{self._slug(domain)}_selected_discoveries.json"
            rec_file.write_text(
                json.dumps(
                    {"domain": domain, "selected_ids": list(req.selected_ids)},
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
            return CapabilityExecutionResult(
                status="completed",
                capability_name=cap,
                domain_name=domain,
                saved=True,
                artifact_path=str(rec_file),
                extension=".json",
                prompt_spec=prompt_spec,
                payload={"selected_ids": list(req.selected_ids)},
                reason="Recorded user-selected discoveries in target folder.",
            )

        # domain_prototype
        prototype_doc = {
            "domain": domain,
            "title": title,
            "steps": list(req.details)
            or [
                f"Inspect domain requirements for {domain}",
                f"Generate prototype model for {title}",
                "Offer user option to save as template or skip",
            ],
            "visual_prompt": prompt_spec.image_prompt,
        }
        saved_path: str | None = None
        saved_ext: str | None = None
        is_saved = False
        if req.save_as_template and req.output_dir and str(req.output_dir).strip():
            out_dir = Path(str(req.output_dir).strip()).expanduser()
            out_dir.mkdir(parents=True, exist_ok=True)
            target = out_dir / f"{self._slug(title) or 'prototype'}.prototype.json"
            target.write_text(json.dumps(prototype_doc, ensure_ascii=False, indent=2), encoding="utf-8")
            saved_path = str(target)
            saved_ext = ".json"
            is_saved = True

        return CapabilityExecutionResult(
            status="completed",
            capability_name=cap,
            domain_name=domain,
            saved=is_saved,
            artifact_path=saved_path,
            extension=saved_ext,
            prompt_spec=prompt_spec,
            payload=prototype_doc,
            reason="Domain prototype built with visual prompt and optional template save.",
        )
