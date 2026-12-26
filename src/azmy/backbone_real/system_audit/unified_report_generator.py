"""
Unified Report Generator - مولد التقارير الموحد
"""
import json
from datetime import datetime
from typing import Dict, Any, List

class UnifiedReportGenerator:
    def __init__(self, metrics: Dict[str, Dict[str, Any]], bottlenecks: List[Dict[str, Any]]):
        self.metrics = metrics
        self.bottlenecks = bottlenecks

    def generate_json(self) -> str:
        report = {
            "timestamp": datetime.now().isoformat(),
            "system_audit_summary": {
                "total_tasks_profiled": len(self.metrics),
                "bottlenecks_detected": len(self.bottlenecks)
            },
            "detailed_metrics": self.metrics,
            "bottleneck_analysis": self.bottlenecks,
            "recommendations": self._generate_recommendations()
        }
        return json.dumps(report, indent=2, ensure_ascii=False)

    def _generate_recommendations(self) -> List[str]:
        if not self.bottlenecks:
            return ["No significant bottlenecks detected. System performance is within optimal thresholds."]
        return [f"Optimize task '{b['task']}': " + "; ".join(b['issues']) for b in self.bottlenecks]
