"""وكيل مراقبة الصحة — يراقب موارد النظام وصحة الوكلاء."""
from __future__ import annotations

import os
import time
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional
from ..base import BaseAgent

logger = logging.getLogger("backbone.health_monitor")


class HealthMonitorAgent(BaseAgent):
    """يراقب حالة النظام وصحة الوكلاء الفرعيين."""
    __test__ = False

    def __init__(self, name: str = "HealthMonitor"):
        super().__init__(name=name)
        self._start_time = time.time()
        self._workflow_count = 0
        self._error_count = 0
        self._specialist_calls = 0
        self._last_check: Optional[Dict[str, Any]] = None

    def check_system(self, system_state: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        فحص شامل لصحة النظام.
        
        Args:
            system_state: حالة النظام (اختياري)
        
        Returns:
            تقرير شامل بالصحة
        """
        self.add_step("check_system", "Evaluating system health")
        
        # جمع المقاييس
        metrics = self._collect_metrics()
        
        # تقييم الصحة
        is_healthy = self._evaluate_health(metrics, system_state)
        
        report = {
            "healthy": is_healthy,
            "message": "System is healthy" if is_healthy else "System needs attention",
            "timestamp": datetime.now().isoformat(),
            "uptime_seconds": time.time() - self._start_time,
            "metrics": metrics,
            "workflow_count": self._workflow_count,
            "error_count": self._error_count,
            "specialist_calls": self._specialist_calls,
        }
        
        self._last_check = report
        
        if is_healthy:
            self.make_decision("system_healthy", "All systems operational", confidence=1.0)
            logger.info("System health check: HEALTHY")
        else:
            self.make_decision("system_unhealthy", "System needs attention", confidence=1.0)
            logger.warning("System health check: UNHEALTHY")
        
        return report

    def _collect_metrics(self) -> Dict[str, Any]:
        """جمع مقاييس النظام."""
        try:
            # استخدام os.urandom للتحقق من توفر العشوائية
            os.urandom(16)
            random_available = True
        except Exception:
            random_available = False
        
        # التحقق من مساحة القرص (إذا كان متاحاً)
        try:
            stat = os.statvfs(os.path.expanduser("~"))
            disk_free_mb = (stat.f_bavail * stat.f_frsize) / (1024 * 1024)
            disk_total_mb = (stat.f_blocks * stat.f_frsize) / (1024 * 1024)
            disk_usage_percent = ((stat.f_blocks - stat.f_bavail) / stat.f_blocks) * 100
        except (AttributeError, OSError):
            disk_free_mb = None
            disk_total_mb = None
            disk_usage_percent = None
        
        return {
            "random_available": random_available,
            "disk_free_mb": disk_free_mb,
            "disk_total_mb": disk_total_mb,
            "disk_usage_percent": disk_usage_percent,
            "process_id": os.getpid(),
        }

    def _evaluate_health(self, metrics: Dict[str, Any], system_state: Optional[Dict[str, Any]]) -> bool:
        """تقييم صحة النظام."""
        import logging
        logger = logging.getLogger('backbone.health_monitor')
        logger.debug(f'Evaluating health: system_state={system_state}')
        """تقييم صحة النظام."""
        # التحقق من الحالة المُمررة
        if system_state and isinstance(system_state, dict):
            if system_state.get("status") != "healthy":
                return False
        
        # التحقق من المقاييس الحرجة
        if not metrics.get("random_available"):
            return False
        
        # التحقق من مساحة القرص (تحذير إذا أقل من 100MB)
        disk_free = metrics.get("disk_free_mb")
        if disk_free is not None and disk_free < 100:
            logger.warning(f"Low disk space: {disk_free:.2f} MB free")
            return False
        
        return True

    def record_workflow(self, success: bool = True) -> None:
        """تسجيل تنفيذ workflow."""
        self._workflow_count += 1
        if not success:
            self._error_count += 1

    def record_specialist_call(self) -> None:
        """تسجيل استدعاء متخصص."""
        self._specialist_calls += 1

    def get_last_report(self) -> Optional[Dict[str, Any]]:
        """الحصول على آخر تقرير صحة."""
        return self._last_check
