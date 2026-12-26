"""Zeroization — مسح آمن للملفات (DoD 5220.22-M).

3 تمريرات: 0x00، 0xFF، عشوائي. ثم fsync + unlink.
لا يدّعي مسح RAM (Python لا يستطيع).
"""
from __future__ import annotations
import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class SecureEraseResult:
    """نتيجة مسح ملف."""
    path: str
    erased: bool
    passes: int = 0
    bytes_written: int = 0
    errors: list[str] = field(default_factory=list)


def _overwrite(path: Path, pattern: bytes, chunk_size: int = 65536) -> int:
    """يكتب pattern على كامل الملف. يعيد عدد البايتات المكتوبة."""
    size = path.stat().st_size
    written = 0
    with path.open("r+b") as f:
        remaining = size
        while remaining > 0:
            n = min(chunk_size, remaining)
            f.write(pattern * (n // len(pattern) + 1))  # write pattern
            written += n
            remaining -= n
        f.flush()
        os.fsync(f.fileno())
    return written


def secure_erase(path: str | Path, passes: int = 3) -> SecureEraseResult:
    """يمسح ملفاً آمناً (DoD 5220.22-M: 3 تمريرات).

    Args:
        path: مسار الملف.
        passes: عدد التمريرات (افتراضي 3).

    Returns:
        SecureEraseResult
    """
    p = Path(path)
    result = SecureEraseResult(path=str(p), erased=False)

    if not p.is_file():
        result.errors.append(f"ملف غير موجود: {p}")
        return result

    try:
        total_written = 0
        patterns = [b"\x00", b"\xff"] + [secrets.token_bytes(4096) for _ in range(max(0, passes - 2))]
        for pat in patterns[:passes]:
            total_written += _overwrite(p, pat)
            result.passes += 1

        result.bytes_written = total_written

        # حذف نهائي
        os.unlink(p)
        result.erased = True
    except Exception as exc:
        result.errors.append(str(exc))
        return result

    return result
