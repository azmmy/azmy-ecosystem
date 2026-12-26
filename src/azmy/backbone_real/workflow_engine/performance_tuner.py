"""مُضبط الأداء الآمن: حقن آليات الحماية من استنفاد الموارد في الوكلاء المولدة"""
import re

class PerformanceTuner:
    """يعدل كود الوكيل المولد لإضافة Bounded Queue و Object Pool"""
    
    def tune(self, agent_code: str) -> str:
        tuned_code = agent_code
        
        # 1. إضافة استيراد asyncio Queue
        if "import asyncio" in tuned_code:
            tuned_code = tuned_code.replace(
                "import asyncio",
                "import asyncio\nfrom collections import deque"
            )
            
        # 2. حقن Object Pool بسيط وفعال داخل فئة الوكيل
        pool_injection = """
    def __init__(self, max_queue_size: int = 1000):
        self.logger = logging.getLogger(__name__)
        self.name = "{agent_name}"
        # طابور محدود السعة لمنع استنفاد الذاكرة (Backpressure)
        self.task_queue = asyncio.Queue(maxsize=max_queue_size)
        # مسبح كائنات بسيط لإعادة تدوير قواميس البيانات وتقليل عبء GC
        self._payload_pool = deque(maxlen=500)
"""
        tuned_code = re.sub(
            r'def __init__\(self\):.*?self\.name = ".*?"',
            pool_injection,
            tuned_code,
            flags=re.DOTALL
        )
        
        # 3. تعديل دالة execute لاستخدام الطابور المحدود وإعادة التدوير
        execute_replacement = """    async def execute(self, payload: dict) -> dict:
        \"\"\"نقطة التنفيذ الرئيسية مع حماية من استنفاد الموارد\"\"\"
        # فرض الضغط العكسي إذا كان الطابور ممتلئاً
        if self.task_queue.qsize() >= self.task_queue.maxsize:
            self.logger.warning("النظام تحت ضغط عالٍ: رفض المهمة لمنع استنفاد الذاكرة")
            return {"status": "rejected", "message": "System backpressure active"}
            
        await self.task_queue.put(payload)
        try:
            # محاولة إعادة استخدام كائن من المسبح لتقليل عبء GC
            clean_payload = self._payload_pool.popleft() if self._payload_pool else {}
            clean_payload.update(payload)
            
            result = process_sensor_data(clean_payload)
            
            # إعادة الكائن للمسبح بعد المعالجة (مسح البيانات الحساسة أولاً)
            clean_payload.clear()
            self._payload_pool.append(clean_payload)
            
            return {"status": "success", "data": result}
        except ValueError as ve:
            self.logger.warning(f"خطأ في التحقق من البيانات: {ve}")
            return {"status": "validation_error", "message": str(ve)}
        except Exception as e:
            self.logger.error(f"فشل التنفيذ: {e}")
            return {"status": "error", "message": str(e)}
        finally:
            # ضمان إزالة المهمة من الطابور
            if not self.task_queue.empty():
                self.task_queue.get_nowait()
"""
        tuned_code = re.sub(
            r'async def execute\(self, payload: Dict\[str, Any\]\) -> Dict\[str, Any\]:.*?return \{"status": "error", "message": str\(e\)\}',
            execute_replacement,
            tuned_code,
            flags=re.DOTALL
        )
        
        return tuned_code
