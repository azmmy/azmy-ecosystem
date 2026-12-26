"""مولد الحمل الآمن (Secure Load Generator) - مع عزل العمليات"""
import asyncio
import time
import logging
from typing import Callable, Dict, Any, List
from dataclasses import dataclass, field
import statistics

@dataclass
class StressTestConfig:
    """إعدادات اختبار الإجهاد"""
    total_requests: int = 1000
    concurrent_limit: int = 100
    timeout_seconds: float = 30.0
    ramp_up_seconds: float = 5.0

@dataclass
class StressTestResult:
    """نتيجة اختبار الإجهاد"""
    total_requests: int
    successful_requests: int
    failed_requests: int
    avg_response_time_ms: float
    p95_response_time_ms: float
    p99_response_time_ms: float
    requests_per_second: float
    error_rate_percent: float

class LoadGenerator:
    """مولد حمل آمن مع حدود صارمة"""
    
    def __init__(self, config: StressTestConfig):
        self.config = config
        self.logger = logging.getLogger("backbone.testing.stress.load_generator")
        self._response_times: List[float] = []
        self._success_count = 0
        self._failure_count = 0
    
    async def _execute_single_request(self, request_func: Callable, request_id: int) -> bool:
        """تنفيذ طلب واحد مع قياس الوقت"""
        start_time = time.time()
        try:
            await asyncio.wait_for(request_func(request_id), timeout=self.config.timeout_seconds)
            elapsed_ms = (time.time() - start_time) * 1000
            self._response_times.append(elapsed_ms)
            self._success_count += 1
            return True
        except asyncio.TimeoutError:
            self._failure_count += 1
            self.logger.warning(f"طلب {request_id} تجاوز المهلة")
            return False
        except Exception as e:
            self._failure_count += 1
            self.logger.error(f"طلب {request_id} فشل: {e}")
            return False
    
    async def run_stress_test(self, request_func: Callable) -> StressTestResult:
        """تشغيل اختبار الإجهاد"""
        self.logger.info(f"بدء اختبار الإجهاد: {self.config.total_requests} طلب، {self.config.concurrent_limit} متزامن")
        
        start_time = time.time()
        
        # إنشاء semaphore للتحكم في التزامن
        semaphore = asyncio.Semaphore(self.config.concurrent_limit)
        
        async def limited_request(request_id: int):
            async with semaphore:
                return await self._execute_single_request(request_func, request_id)
        
        # إنشاء جميع المهام
        tasks = [limited_request(i) for i in range(self.config.total_requests)]
        
        # تنفيذ جميع المهام
        await asyncio.gather(*tasks, return_exceptions=True)
        
        total_time = time.time() - start_time
        
        # حساب المقاييس
        if self._response_times:
            avg_time = statistics.mean(self._response_times)
            sorted_times = sorted(self._response_times)
            p95_idx = int(len(sorted_times) * 0.95)
            p99_idx = int(len(sorted_times) * 0.99)
            p95_time = sorted_times[min(p95_idx, len(sorted_times) - 1)]
            p99_time = sorted_times[min(p99_idx, len(sorted_times) - 1)]
        else:
            avg_time = p95_time = p99_time = 0.0
        
        total_requests = self._success_count + self._failure_count
        rps = total_requests / total_time if total_time > 0 else 0
        error_rate = (self._failure_count / total_requests * 100) if total_requests > 0 else 0
        
        result = StressTestResult(
            total_requests=total_requests,
            successful_requests=self._success_count,
            failed_requests=self._failure_count,
            avg_response_time_ms=avg_time,
            p95_response_time_ms=p95_time,
            p99_response_time_ms=p99_time,
            requests_per_second=rps,
            error_rate_percent=error_rate
        )
        
        self.logger.info(f"اكتمل اختبار الإجهاد: {result.successful_requests}/{result.total_requests} ناجح")
        return result
