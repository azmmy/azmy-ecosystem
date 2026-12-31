"""
PTX/SASS Analyzer - محلل PTX/SASS العكسي
يحلل التعليمات منخفضة المستوى ويشخص الاختناقات.
Zero external dependencies.
"""
import re
from typing import List, Dict, Any
from dataclasses import dataclass

@dataclass
class Bottleneck:
    type: str
    count: int
    severity: str  # "low", "medium", "high"
    description: str

class PTX_SASS_Analyzer:
    def __init__(self):
        self._instructions: List[str] = []
        self._bottlenecks: List[Bottleneck] = []

    def load_ptx(self, ptx_code: str) -> None:
        """تحميل كود PTX للتحليل"""
        self._instructions = [
            line.strip()
            for line in ptx_code.split('\n')
            if line.strip() and not line.strip().startswith('//')
        ]

    def analyze_membar_stalls(self) -> int:
        """كشف عمليات MEMBAR (اختناقات الذاكرة)"""
        count = sum(1 for inst in self._instructions if 'membar' in inst.lower())
        if count > 0:
            self._bottlenecks.append(Bottleneck(
                type="MEMBAR",
                count=count,
                severity="high" if count > 10 else "medium",
                description=f"Detected {count} memory barrier instructions"
            ))
        return count

    def analyze_branch_divergence(self) -> int:
        """كشف تفرع غير متسق (Branch Divergence)"""
        branch_count = sum(1 for inst in self._instructions if 'bra' in inst.lower() or 'if' in inst.lower())
        if branch_count > 5:
            self._bottlenecks.append(Bottleneck(
                type="BRANCH_DIVERGENCE",
                count=branch_count,
                severity="high",
                description=f"Detected {branch_count} branch instructions causing divergence"
            ))
        return branch_count

    def analyze_register_pressure(self) -> Dict[str, int]:
        """تقدير ضغط المسجلات"""
        reg_usage = {}
        for inst in self._instructions:
            regs = re.findall(r'%r\d+', inst)
            for reg in regs:
                reg_usage[reg] = reg_usage.get(reg, 0) + 1

        max_pressure = max(reg_usage.values()) if reg_usage else 0
        if max_pressure > 32:
            self._bottlenecks.append(Bottleneck(
                type="REGISTER_PRESSURE",
                count=max_pressure,
                severity="high" if max_pressure > 64 else "medium",
                description=f"High register pressure: {max_pressure} registers used"
            ))

        return {"max_registers": max_pressure, "unique_registers": len(reg_usage)}

    def get_bottlenecks(self) -> List[Dict[str, Any]]:
        """الحصول على جميع الاختناقات المكتشفة"""
        return [
            {
                "type": b.type,
                "count": b.count,
                "severity": b.severity,
                "description": b.description
            }
            for b in self._bottlenecks
        ]
