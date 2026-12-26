from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable, Sequence

try:
    import arabic_reshaper

    _RESHAPER_READY = True
except ImportError:
    arabic_reshaper = None
    _RESHAPER_READY = False

try:
    from bidi.algorithm import get_display

    _BIDI_READY = True
except ImportError:
    get_display = None
    _BIDI_READY = False

try:
    from tabulate import tabulate

    _TABULATE_READY = True
except ImportError:
    _TABULATE_READY = False

_ARABIC_WORD_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]+")


def is_arabic_shaper_ready() -> bool:
    return _RESHAPER_READY


def shape_for_display(text: str, use_bidi: bool = False) -> str:
    """يربط الحروف العربية للعرض البصري دون تشويه حدود الجداول أو المسارات."""
    if not text:
        return ""
    out = text
    if _RESHAPER_READY and arabic_reshaper is not None:
        try:
            out = _ARABIC_WORD_RE.sub(lambda m: arabic_reshaper.reshape(m.group(0)), out)
        except Exception:
            out = text
    if use_bidi and _BIDI_READY and get_display is not None:
        try:
            return get_display(out)
        except Exception:
            return out
    return out


def term_print(text: str) -> None:
    print(shape_for_display(text))


def render_outputs_summary(
    view_mode: str,
    file_paths: Iterable[str | Path],
    statuses: Sequence[str] | None = None,
) -> None:
    """يعرض ملخص المخرجات وحالتها في الطرفية بجدول واضح دون كسر الأعمدة."""
    paths = [Path(p) for p in file_paths]
    rows: list[list[str]] = []
    for idx, p in enumerate(paths):
        st = statuses[idx] if statuses and idx < len(statuses) else ("ready" if p.exists() else "missing")
        sz = p.stat().st_size if p.exists() else 0
        rows.append([
            shape_for_display(p.name),
            shape_for_display(st),
            p.suffix or "",
            shape_for_display(f"{sz} بايت"),
            str(p),
        ])

    shaper_label = shape_for_display("مفعّل" if _RESHAPER_READY else "احتياطي")
    header_line = shape_for_display(f"ملخص المخرجات | وضع العرض: {view_mode} | التشكيل العربي: {shaper_label}")
    print("\n" + header_line)

    headers = [shape_for_display(h) for h in ("الملف", "الحالة", "الامتداد", "الحجم", "المسار")]
    if _TABULATE_READY:
        print(tabulate(rows, headers=headers, tablefmt="psql"))
    else:
        print(" | ".join(headers))
        for r in rows:
            print(" | ".join(r))
