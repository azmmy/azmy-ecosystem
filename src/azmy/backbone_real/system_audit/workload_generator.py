"""
Workload Generator - مولد حمل العمل
يولد مهام اصطناعية منسقة لمحاكاة الحمل على وحدات النظام المختلفة.
Zero external dependencies.
"""
import time

class WorkloadGenerator:
    def generate_cpu_bound_task(self, iterations: int = 10000) -> int:
        """مهمة مرتبطة بالمعالج (حسابات رياضية)"""
        result = 0
        for _ in range(iterations):
            result += 1
        return result

    def generate_memory_bound_task(self, size: int = 10000) -> list:
        """مهمة مرتبطة بالذاكرة (تخصيص هياكل بيانات)"""
        return [0] * size

    def generate_mixed_workload(self, duration_seconds: float = 1.0) -> int:
        """مهمة مختلطة تحاكي تدفق عمل حقيقي"""
        start = time.time()
        ops = 0
        while time.time() - start < duration_seconds:
            self.generate_cpu_bound_task(1000)
            self.generate_memory_bound_task(1000)
            ops += 1
        return ops
