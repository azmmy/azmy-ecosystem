"""Self-Log — log self-healing events to V4_JOURNAL.md."""
from __future__ import annotations
import datetime
from pathlib import Path

from ..paths import get_vault_dir


def self_log(project: str, check_result, repair_result=None) -> None:
    """Log self-check/repair to V4_JOURNAL.md."""
    journal = get_vault_dir() / "00_INDEX" / "V4_JOURNAL.md"
    journal.parent.mkdir(parents=True, exist_ok=True)

    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = []
    lines.append(f"\n## SELF-HEALING {ts} — {project}")
    lines.append(f"- **check:** {'PASSED' if check_result.passed else 'FAILED'}")
    if not check_result.passed:
        lines.append(f"- **failures:** {', '.join(check_result.failures)}")
    if repair_result is not None:
        lines.append(f"- **repair:** {'SUCCESS' if repair_result.repaired else 'FAILED'}")
        lines.append(f"- **actions:** {', '.join(repair_result.actions)}")
        if repair_result.failed:
            lines.append(f"- **failed:** {', '.join(repair_result.failed)}")
        if repair_result.search_request:
            lines.append(f"- **search_request:**")
            for line in repair_result.search_request.split("\n"):
                lines.append(f"  {line}")
    lines.append("")

    with open(journal, "a", encoding="utf-8") as f:
        f.write("\n".join(lines))
