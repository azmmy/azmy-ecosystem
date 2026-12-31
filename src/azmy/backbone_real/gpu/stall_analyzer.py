"""Stall Analyzer — backward-compatible facade + Advanced analyzer.

- analyze_stalls(ptx_code) -> List[Dict]: legacy API (uses PTX engine).
- AdvancedStallAnalyzer(instructions): new API (SASS-level analysis).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List


# ═══ Legacy API (v3.13.4) ═══

def analyze_stalls(ptx_code: str) -> List[Dict[str, Any]]:
    """Analyzes PTX code for stalls and hazards (legacy API)."""
    from .ptx.analyzer import analyze_ptx_code
    return analyze_ptx_code(ptx_code)


# ═══ New API (v3.13.5+) ═══

@dataclass(frozen=True)
class StallReport:
    stall_type: str
    affected_address: str
    severity: str
    recommendation: str


class AdvancedStallAnalyzer:
    """SASS-level stall analyzer (new API)."""

    def __init__(self, instructions: List):
        self.instructions = instructions

    def analyze(self) -> List[StallReport]:
        reports = []
        for inst in self.instructions:
            if any(op in inst.opcode for op in ["LD", "ST", "LDC"]):
                reports.append(StallReport(
                    stall_type="LONG_SCOREBOARD_STALL",
                    affected_address=inst.address,
                    severity="HIGH",
                    recommendation=(
                "تطبيق تقسيم الذاكرة المشتركة (Shared Memory Tiling) "
                "لتقليل الوصول المتكرر للذاكرة العالمية.",
            )
                ))
            elif "FFMA" in inst.opcode or "IMAD" in inst.opcode:
                reports.append(StallReport(
                    stall_type="MATH_PIPE_THROTTLE",
                    affected_address=inst.address,
                    severity="MEDIUM",
                    recommendation="تحسين استغلال وحدات الحساب أو ضبط ضغط المسجلات (--maxrregcount).",
                ))
        return reports
