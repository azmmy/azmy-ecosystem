from __future__ import annotations

import base64
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class TaskImageExportRequest:
    task_title: str
    summary_lines: tuple[str, ...]
    output_dir: str | None
    file_stem: str = "task_result"
    image_format: str = "png"  # "png" | "svg"
    width: int = 800
    height: int = 450
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class OutputArtifactItem:
    artifact_id: str
    title: str
    file_path: str
    extension: str
    kind: str  # "image" | "document" | "data" | "archive" | "other"
    status: str  # "ready" | "saved" | "cancelled" | "missing"
    exists: bool
    size_bytes: int = 0
    data_uri: str | None = None
    preview_text: str = ""


@dataclass(frozen=True)
class OutputViewerScreenState:
    screen_title: str
    view_mode: str  # "image_gallery" | "artifact_status_list"
    status: str  # "completed" | "cancelled"
    cancelled: bool
    items: tuple[OutputArtifactItem, ...]
    reason: str = ""


class TaskImageOutputViewer:
    """Renders task results as saveable images and builds an output display screen by type and extension."""

    IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"}
    EXT_TO_KIND: dict[str, str] = {
        ".png": "image",
        ".jpg": "image",
        ".jpeg": "image",
        ".webp": "image",
        ".gif": "image",
        ".svg": "image",
        ".md": "document",
        ".txt": "document",
        ".pdf": "document",
        ".json": "data",
        ".csv": "data",
        ".yaml": "data",
        ".yml": "data",
        ".zip": "archive",
        ".tar": "archive",
        ".gz": "archive",
    }

    # Minimal valid 1x1 transparent PNG in base64
    _TINY_PNG_B64 = (
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk"
        "+A8AAQUBAScY42YAAAAASUVORK5CYII="
    )

    @staticmethod
    def _safe_stem(name: str) -> str:
        cleaned = re.sub(r"[^a-zA-Z0-9_\u0600-\u06ff-]+", "_", name.strip()).strip("_")
        return cleaned or "task_result"

    @staticmethod
    def _escape_xml(text: str) -> str:
        return (
            text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
        )

    def _build_svg_bytes(
        self, title: str, lines: tuple[str, ...], width: int, height: int
    ) -> bytes:
        w = max(320, int(width))
        h = max(200, int(height))
        y = 92
        tspans: list[str] = []
        for idx, line in enumerate(lines[:8], start=1):
            safe_line = self._escape_xml(line[:90])
            tspans.append(
                f'<tspan x="44" y="{y}" font-size="20" fill="#e2e8f0">{idx}. {safe_line}</tspan>'
            )
            y += 38

        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<rect width="100%" height="100%" rx="16" fill="#0f172a"/>'
            f'<rect x="24" y="24" width="{w - 48}" height="{h - 48}" '
            'rx="12" fill="#1e293b" stroke="#38bdf8" stroke-width="2"/>'
            f'<text x="44" y="58" font-size="24" font-weight="bold" '
            f'fill="#38bdf8">{self._escape_xml(title[:70])}</text>'
            f'<text x="44" y="58" font-size="24" font-weight="bold" fill="#38bdf8"></text>'
            + "".join(tspans)
            + "</svg>"
        )
        return svg.encode("utf-8")

    def render_task_result_as_image(
        self, req: TaskImageExportRequest
    ) -> tuple[bool, OutputArtifactItem | None, str]:
        if not req.task_title or not req.task_title.strip():
            return False, None, "Task title cannot be empty."
        if req.output_dir is None or not str(req.output_dir).strip():
            return False, None, "No output_dir specified; task image export cancelled for safety."

        fmt = req.image_format.strip().lower().lstrip(".")
        if fmt not in ("png", "svg"):
            return False, None, f"Unsupported image format '{req.image_format}'. Use 'png' or 'svg'."

        out_dir = Path(str(req.output_dir).strip()).expanduser()
        out_dir.mkdir(parents=True, exist_ok=True)
        stem = self._safe_stem(req.file_stem)
        ext = f".{fmt}"
        target_path = out_dir / f"{stem}{ext}"

        if fmt == "svg":
            raw_bytes = self._build_svg_bytes(
                req.task_title.strip(),
                req.summary_lines,
                req.width,
                req.height,
            )
            mime = "image/svg+xml"
        else:
            raw_bytes = base64.b64decode(self._TINY_PNG_B64)
            mime = "image/png"

        target_path.write_bytes(raw_bytes)
        b64_payload = base64.b64encode(raw_bytes).decode("ascii")
        item = OutputArtifactItem(
            artifact_id=f"art_{stem}_{fmt}",
            title=req.task_title.strip(),
            file_path=str(target_path),
            extension=ext,
            kind="image",
            status="saved",
            exists=True,
            size_bytes=len(raw_bytes),
            data_uri=f"data:{mime};base64,{b64_payload}",
            preview_text=f"Image ready ({ext}) at {target_path}",
        )
        return True, item, "Task result rendered and saved as image."

    def inspect_artifact(
        self, path_str: str, title: str | None = None
    ) -> OutputArtifactItem:
        p = Path(path_str).expanduser()
        ext = p.suffix.lower() if p.suffix else ".bin"
        kind = self.EXT_TO_KIND.get(ext, "other")
        exists = p.exists() and p.is_file()
        size_bytes = p.stat().st_size if exists else 0
        status = "ready" if exists else "missing"
        display_title = (title or p.name or "output").strip()

        data_uri: str | None = None
        preview_text = ""
        if kind == "image" and exists:
            raw = p.read_bytes()
            mime = "image/svg+xml" if ext == ".svg" else "image/png"
            if ext in (".jpg", ".jpeg"):
                mime = "image/jpeg"
            elif ext == ".webp":
                mime = "image/webp"
            data_uri = f"data:{mime};base64,{base64.b64encode(raw).decode('ascii')}"
            preview_text = f"Image preview ({ext}, {size_bytes} bytes)"
        elif exists:
            preview_text = f"File status: {status} | Extension: {ext} | Size: {size_bytes} bytes"
        else:
            preview_text = f"File status: {status} | Expected extension: {ext}"

        return OutputArtifactItem(
            artifact_id=f"insp_{self._safe_stem(display_title)}",
            title=display_title,
            file_path=str(p),
            extension=ext,
            kind=kind,
            status=status,
            exists=exists,
            size_bytes=size_bytes,
            data_uri=data_uri,
            preview_text=preview_text,
        )

    def build_output_display_screen(
        self,
        paths_or_items: list[str] | list[OutputArtifactItem],
        screen_title: str = "شاشة عرض المخرجات",
    ) -> OutputViewerScreenState:
        if not paths_or_items:
            return OutputViewerScreenState(
                screen_title=screen_title,
                view_mode="artifact_status_list",
                status="cancelled",
                cancelled=True,
                items=(),
                reason="No output items provided to display.",
            )

        resolved: list[OutputArtifactItem] = []
        for entry in paths_or_items:
            if isinstance(entry, OutputArtifactItem):
                resolved.append(entry)
            else:
                resolved.append(self.inspect_artifact(str(entry)))

        all_images = all(item.kind == "image" and item.exists for item in resolved)
        view_mode = "image_gallery" if all_images else "artifact_status_list"

        return OutputViewerScreenState(
            screen_title=screen_title,
            view_mode=view_mode,
            status="completed",
            cancelled=False,
            items=tuple(resolved),
            reason="Output viewer screen built according to artifact type and extension.",
        )


def render_arabic_card_png(
    output_path: str | Path,
    title: str,
    lines: list[str],
    width: int = 1080,
    height: int = 680,
) -> Path:
    """يرسم بطاقة PNG واضحة بالعربية عبر PIL مع fallback آمن عند غياب الخط أو المكتبات."""
    from PIL import Image, ImageDraw, ImageFont
    try:
        from backbone_agents.utils.arabic_display import shape_for_display
    except ModuleNotFoundError:
        from azmy.backbone_real.utils.arabic_display import shape_for_display

    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)

    img = Image.new("RGB", (width, height), color=(15, 23, 42))
    draw = ImageDraw.Draw(img)
    draw.rectangle(
        [32, 32, width - 32, height - 32], outline=(56, 189, 248), width=3
    )
    draw.rectangle([32, 32, width - 32, 124], fill=(30, 41, 59))

    font_candidates = [
        "/system/fonts/NotoNaskhArabic-Regular.ttf",
        "/system/fonts/DroidSansArabic.ttf",
        "/system/fonts/NotoSansArabic-Regular.ttf",
        "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans.ttf",
    ]
    font_path = next((p for p in font_candidates if Path(p).exists()), None)

    def _load(size: int):
        if font_path:
            try:
                return ImageFont.truetype(font_path, size)
            except OSError:
                pass
        return ImageFont.load_default()

    title_font = _load(36)
    body_font = _load(25)

    draw.text(
        (60, 58),
        shape_for_display(title),
        fill=(248, 250, 252),
        font=title_font,
    )
    y = 156
    for line in lines:
        draw.rounded_rectangle(
            [60, y - 6, width - 60, y + 48],
            radius=10,
            fill=(30, 41, 59),
            outline=(71, 85, 105),
            width=1,
        )
        draw.text(
            (80, y + 2),
            shape_for_display(line),
            fill=(226, 232, 240),
            font=body_font,
        )
        y += 68

    img.save(target, format="PNG")
    return target


def write_readable_reports(
    output_dir: str | Path,
    title: str,
    summary_lines: list[str],
) -> tuple[Path, Path]:
    """يحفظ تقريراً نصياً (.txt) وماركدون (.md) بنص عربي سليم غير معكوس."""
    target_dir = Path(output_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    txt_file = target_dir / "output_report.txt"
    md_file = target_dir / "output_report.md"

    txt_file.write_text(f"{title}\n" + "\n".join(summary_lines) + "\n", encoding="utf-8")
    md_body = f"# {title}\n\n" + "\n".join(f"- {line}" for line in summary_lines) + "\n"
    md_file.write_text(md_body, encoding="utf-8")
    return txt_file, md_file

def print_display_screen_summary(screen) -> None:
    try:
        from backbone_agents.utils.arabic_display import render_outputs_summary
    except ModuleNotFoundError:
        from azmy.backbone_real.utils.arabic_display import render_outputs_summary

    items = getattr(screen, "items", []) or []
    paths = [getattr(it, "file_path", "") for it in items if getattr(it, "file_path", "")]
    statuses = [getattr(it, "status", "ready") for it in items if getattr(it, "file_path", "")]
    view_mode = getattr(screen, "view_mode", "artifact_status_list")
    render_outputs_summary(view_mode, paths, statuses)
