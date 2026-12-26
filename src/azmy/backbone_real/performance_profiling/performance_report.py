"""
Performance Report - مولد تقارير الأداء
يجمع المقاييس ويولد توصيات تحسين تلقائية.
Zero external dependencies.
"""
import json
from typing import Dict, Any, List
from datetime import datetime


class PerformanceReport:
    def __init__(self, function_metrics: Dict[str, Dict[str, float]], memory_metrics: Dict[str, Dict[str, float]]):
        self.function_metrics = function_metrics
        self.memory_metrics = memory_metrics

    def generate_json(self) -> str:
        report = {
            "timestamp": datetime.now().isoformat(),
            "function_profiling": self.function_metrics,
            "memory_profiling": self.memory_metrics,
            "recommendations": self._generate_recommendations()
        }
        return json.dumps(report, indent=2, ensure_ascii=False)

    def _generate_recommendations(self) -> List[str]:
        recommendations = []
        
        # تحليل زمن التنفيذ (عتبة: 100ms متوسط)
        for func, metrics in self.function_metrics.items():
            if metrics["calls"] > 0:
                avg_time = metrics["total_time"] / metrics["calls"]
                if avg_time > 0.1:
                    recommendations.append(
                        f"Function '{func}' has high average execution time ({avg_time:.3f}s). Consider optimization."
                    )
        
        # تحليل الذاكرة (عتبة: 10MB ذروة)
        for func, metrics in self.memory_metrics.items():
            peak_mb = metrics["peak_memory_bytes"] / (1024 * 1024)
            if peak_mb > 10.0:
                recommendations.append(
                    f"Function '{func}' has high peak memory usage ({peak_mb:.2f} MB). Consider memory optimization."
                )
                
        if not recommendations:
            recommendations.append("No significant performance issues detected.")
            
        return recommendations
