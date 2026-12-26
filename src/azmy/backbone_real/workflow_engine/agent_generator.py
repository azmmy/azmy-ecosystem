"""مولد الوكلاء المستقلين من سير العمل المحول (مع دعم الوسائط المتعددة الآمن)"""
import re
from dataclasses import dataclass
from typing import List
from .parser import ParsedWorkflow
from .transpiler import TranspiledCode
from .refiner import CodeRefiner

@dataclass
class GeneratedAgentSpec:
    agent_name: str
    description: str
    entry_point: str
    code: str
    dependencies: List[str]

class WorkflowAgentGenerator:
    def generate(self, workflow: ParsedWorkflow, transpiled: TranspiledCode) -> GeneratedAgentSpec:
        clean_name = re.sub(r'[^a-zA-Z0-9_]', '_', workflow.name).lower()
        class_name = "".join(word.capitalize() for word in clean_name.split('_')) + "Agent"
        description = f"وكيل مستقل مولد تلقائياً من سير العمل: {workflow.name}"
        
        refiner = CodeRefiner()
        refined_code = refiner.refine(transpiled.python_code)
        
        has_media_processing = any(keyword in refined_code.lower() or keyword in workflow.name.lower() 
                                   for keyword in ['image', 'video', 'audio', 'png', 'jpeg', 'wav', 'mp4', 'media'])
        
        media_imports = ""
        media_init = ""
        media_execute = ""
        
        if has_media_processing:
            media_imports = """from backbone_agents.multimodal import IngestionGateway, SandboxRunner, LazyMediaLoader, get_native_metadata
"""
            media_init = """        self.media_gateway = IngestionGateway()
        self.media_sandbox = SandboxRunner(max_memory_mb=100, max_time_seconds=10)
"""
            # محاذاة دقيقة (12 مسافة) لتتوافق مع داخل كتلة try:
            media_execute = """            # فحص أمني إلزامي لأي ملفات وسائط في الحمولة
            file_path = payload.get("file_path")
            if file_path:
                analysis = self.media_gateway.analyze_file(file_path)
                if not analysis.is_safe:
                    self.logger.warning(f"رفض ملف غير آمن: {analysis.reason}")
                    self.monitor.record_execution("validation_error")
                    return {"status": "validation_error", "message": analysis.reason}
                
                # استخراج البيانات الوصفية بأمان داخل الـ Sandbox
                meta_result = self.media_sandbox.execute(get_native_metadata, file_path, analysis.media_type.value)
                if meta_result.success:
                    self.logger.info(f"تم تحليل الوسائط بنجاح: {meta_result.result}")
                    self.monitor.record_execution("success", payload_sample={"file_type": analysis.media_type.value, "size": analysis.size_bytes})
                else:
                    self.logger.error(f"فشل تحليل الوسائط: {meta_result.error}")
                    self.monitor.record_execution("error")
                    return {"status": "error", "message": meta_result.error}
"""

        agent_code = f"""# -*- coding: utf-8 -*-
\"\"\"
{description}
تم التوليد بواسطة محرك معالجة سير العمل في منصة Backbone Agents
الإصدار: v3.10.6-wave88
\"\"\"
import asyncio
import logging
from typing import Dict, Any
from collections import deque

from backbone_agents.workflow_engine.monitor import WorkflowAgentMonitor
{media_imports}
{refined_code}

class {class_name}:
    def __init__(self, max_queue_size: int = 1000):
        self.logger = logging.getLogger(__name__)
        self.name = "{clean_name}"
        self.task_queue = asyncio.Queue(maxsize=max_queue_size)
        self._payload_pool = deque(maxlen=500)
        self.monitor = WorkflowAgentMonitor(self.name)
{media_init}
    async def execute(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        self.logger.info(f"جاري تنفيذ الوكيل: {{self.name}}")
        
        if self.task_queue.qsize() >= self.task_queue.maxsize:
            self.monitor.record_execution("rejected")
            return {{"status": "rejected", "message": "System backpressure active"}}
            
        await self.task_queue.put(payload)
        try:
            clean_payload = self._payload_pool.popleft() if self._payload_pool else {{}}
            clean_payload.update(payload)
            
{media_execute}
            result = process_sensor_data(clean_payload)
            
            clean_payload.clear()
            self._payload_pool.append(clean_payload)
            
            if not payload.get("file_path"):
                self.monitor.record_execution("success", payload_sample=payload)
                
            return {{"status": "success", "data": result}}
        except ValueError as ve:
            self.logger.warning(f"خطأ في التحقق من البيانات: {{ve}}")
            self.monitor.record_execution("validation_error")
            return {{"status": "validation_error", "message": str(ve)}}
        except Exception as e:
            self.logger.error(f"فشل التنفيذ: {{e}}")
            self.monitor.record_execution("error")
            return {{"status": "error", "message": str(e)}}
        finally:
            if not self.task_queue.empty():
                self.task_queue.get_nowait()

    def get_secure_status(self) -> str:
        return self.monitor.get_secure_report()

async def main():
    agent = {class_name}()
    test_payload = {{"temperature": 25.5, "humidity": 60.0, "voltage": 12.0, "timestamp": "2026-11-22T10:00:00Z"}}
    result = await agent.execute(test_payload)
    print(f"نتيجة الوكيل: {{result}}")
    print("\\n" + agent.get_secure_status())

if __name__ == "__main__":
    asyncio.run(main())
"""
        return GeneratedAgentSpec(
            agent_name=clean_name,
            description=description,
            entry_point=f"{clean_name}_agent.py",
            code=agent_code,
            dependencies=[]
        )
