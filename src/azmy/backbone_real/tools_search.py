"""backbone search — text search across docs, contracts, and source."""
from __future__ import annotations
import re
from .paths import get_projects_dir as _get_projects_dir, get_vault_dir
from pathlib import Path


def _search_paths() -> list[Path]:
    """تُحسب عند كل نداء — آمنة إذا تغيّر BACKBONE_VAULT_DIR وقت التشغيل."""
    vault = get_vault_dir()
    return [
        vault / "00_INDEX" / "V4_JOURNAL.md",
        vault / "ENGINEERING_COVENANT.md",
        vault / "ENVIRONMENT.md",
        vault / "ROLLBACK.md",
        Path.cwd() / "README.md",
        _get_projects_dir(),
        Path.cwd() / "src" / "backbone_agents",
    ]


# لقطة قديمة للتوافق الخلفي مع أي مستدعٍ يقرأ SEARCH_PATHS مباشرة.
# المستدعون الجدد: استخدموا _search_paths() (يُحسب وقت كل نداء).
SEARCH_PATHS = _search_paths()


def search(query: str, max_results: int = 20) -> list[tuple[str, int, str]]:
    """Search for a query. Returns list of (file, line_no, line_content)."""
    results = []
    pattern = re.compile(re.escape(query), re.IGNORECASE)
    for base in _search_paths():
        if not base.exists():
            continue
        if base.is_file():
            _search_file(base, pattern, results, max_results)
        else:
            for f in base.rglob("*"):
                if f.is_file() and f.suffix in (".md", ".json", ".py", ".toml", ".txt"):
                    _search_file(f, pattern, results, max_results)
                    if len(results) >= max_results:
                        return results
        if len(results) >= max_results:
            break
    return results


def _search_file(path: Path, pattern: re.Pattern, results: list, max_results: int) -> None:
    try:
        content = path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return
    for i, line in enumerate(content.split("\n"), 1):
        if pattern.search(line):
            results.append((str(path), i, line.strip()[:120]))
            if len(results) >= max_results:
                return
