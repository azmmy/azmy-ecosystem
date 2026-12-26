"""Transpiler — v8.8.

Converts code from one framework to another via IR.

Flow:
1. decompile(source_code, from_framework) -> contract
2. compile(contract, to_framework) -> code
"""
from __future__ import annotations
import tempfile
from pathlib import Path


def transpile(source_code: str, from_framework: str, to_framework: str) -> str:
    """Transpile code from one framework to another via IR."""
    # 1. decompile: كود → عقد
    from ..ast import decompile
    contract = decompile(source_code, framework=from_framework)

    # 2. compile: عقد → كود (في مجلد مؤقت)
    from ..compilers import get
    compiler = get(to_framework)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)
        paths = compiler.compile(contract, output_dir=tmpdir_path)
        if not paths or not isinstance(paths, list) or len(paths) == 0:
            raise RuntimeError("فشل التوليد — لم يُنتج الملف")
        # اقرأ الملف قبل حذف المجلد
        path = paths[0]
        if not path.is_file():
            raise RuntimeError(f"الملف غير موجود: {path}")
        return path.read_text(encoding="utf-8")


def transpile_file(source_path: Path, from_framework: str, to_framework: str) -> str:
    """Transpile a file (read → transpile → return code)."""
    source_code = source_path.read_text(encoding="utf-8")
    return transpile(source_code, from_framework, to_framework)
