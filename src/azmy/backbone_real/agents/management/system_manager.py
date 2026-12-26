"""SystemManager — ينسّق المراحل 1 إلى 5 مع عزل الباترنز وبوابة الاختبارات الانتقائية والشفاء الذاتي."""
from __future__ import annotations

import asyncio
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from ...self_healing import HealingDecision, SelfHealingAgent
from ..analysis.classifier_agent import ClassifierAgent
from ..analysis.task_reader_agent import TaskReaderAgent
from ..base import BaseAgent
from ..ingest.input_splitter import InputSplitter
from ..monitoring.health_monitor_agent import HealthMonitorAgent
from ..monitoring.safety_validator import SafetyValidator
from ..patterns.pattern_registry import PatternRegistry
from ..patterns.pattern_selector import PatternSelector
from .selective_test_gate import SelectiveTestGate
from ...sandbox.limits import ResourceLimits
from ...sandbox.policy import SandboxPolicy
from ..patterns.specialist_ref import SpecialistRef
from ...sandbox.runner import run_sandboxed
from ...sandbox.limits import ResourceLimits



# === AUTO_PATTERN_FALLBACK_HELPER ===
def _auto_scaffold_missing_pattern(registry, input_type: str, context: str, project_dir):
    """ينشئ ويسجل باترناً ووكيلاً مختصاً تلقائياً عند عدم وجود باترن مطابق."""
    if registry is None or not input_type:
        return None
    try:
        from ..patterns.auto_scaffold import auto_create_pattern
    except Exception:
        return None
    norm_type = "".join(ch if (ch.isalnum() or ch == "_") else "_" for ch in str(input_type).strip().lower()).strip("_") or "custom"
    pattern_name = f"{norm_type}_pattern"
    task_name = (str(context).strip() if context else "analyze") or "analyze"
    spec, _agent = auto_create_pattern(
        registry,
        pattern_name,
        input_type=norm_type,
        tasks=[task_name],
        project_dir=project_dir,
        write_files=False,
    )
    return spec


class SystemManager(BaseAgent):
    """ينسّق فحص السلامة، تقسيم المدخلات، التحليل المتوازي، والانتقاء المعزول للباترن."""

    def __init__(
        self,
        pattern_registry: Optional[PatternRegistry] = None,
        health_monitor: Optional[HealthMonitorAgent] = None,
        safety_validator: Optional[SafetyValidator] = None,
        input_splitter: Optional[InputSplitter] = None,
        classifier: Optional[ClassifierAgent] = None,
        task_reader: Optional[TaskReaderAgent] = None,
        test_gate: Optional[SelectiveTestGate] = None,
        self_healer: Optional[SelfHealingAgent] = None,
        project_dir: Optional[Path] = None,
        sandbox_policy: Optional[SandboxPolicy] = None,
        resource_limits: Optional[ResourceLimits] = None,
    ) -> None:
        super().__init__(name="SystemManager")
        root = Path(project_dir) if project_dir else Path.cwd()
        self.project_dir = root
        self.health_monitor = health_monitor or HealthMonitorAgent()
        self.safety_validator = safety_validator or SafetyValidator()
        self.input_splitter = input_splitter or InputSplitter()
        self.classifier = classifier or ClassifierAgent()
        self.task_reader = task_reader or TaskReaderAgent()
        self.pattern_registry = pattern_registry or PatternRegistry()
        self.pattern_selector = PatternSelector(registry=self.pattern_registry)
        self.test_gate = test_gate or SelectiveTestGate(project_dir=root)
        self.self_healer = self_healer or SelfHealingAgent(project_dir=root)
        self.sandbox_policy = sandbox_policy
        self.resource_limits = resource_limits

    async def _analyze_item(self, item: Any, context: str) -> Dict[str, Any]:
        """تحليل عنصر واحد بالتوازي لتحديد نوع المدخل والمهمة."""
        input_type, task = await asyncio.gather(
            asyncio.to_thread(self.classifier.classify, item),
            asyncio.to_thread(self.task_reader.read_task, context),
        )
        return {"item": item, "input_type": input_type, "task": task}

    def evaluate_healing_candidate(
        self,
        test_content: str,
        test_filename: str = "test_healing_candidate.py",
        cleanup: bool = True,
    ) -> Dict[str, Any]:
        """تقييم كود اختبار مرشح عبر SelfHealingAgent وتنظيفه اختيارياً."""
        decision: HealingDecision = self.self_healer.evaluate_generated_code(
            test_content=test_content,
            test_filename=test_filename,
        )
        if cleanup:
            self.self_healer.cleanup_test(test_filename)
        return {
            "accepted": decision.accepted,
            "reason": decision.reason,
            "test_filename": test_filename,
            "cleaned": cleanup,
        }

    async def run_workflow_async(
        self,
        inputs: Any,
        context: str = "analyze",
        system_state: Optional[Dict[str, Any]] = None,
        preferred_pattern: Optional[str] = None,
        execute_specialists: bool = True,
        run_scoped_tests: bool = False,
        scoped_test_timeout: int = 60,
        healing_candidate: Optional[Dict[str, Any]] = None,
        sandbox_policy: Optional[SandboxPolicy] = None,
        resource_limits: Optional[ResourceLimits] = None,
    ) -> Dict[str, Any]:
        """تشغيل دورة التنسيق الكاملة مع دعم البوابة الانتقائية والشفاء الذاتي."""
        self.add_step("run_workflow", f"Starting workflow for context='{context}'")

        health = self.health_monitor.check_system(
            system_state if system_state is not None else {"status": "healthy"}
        )
        if not health.get("healthy", False):
            self.make_decision("workflow_blocked_health", "System unhealthy", confidence=1.0)
            return {"status": "blocked", "reason": "system_unhealthy", "health": health, "results": []}

        items = self.input_splitter.split(inputs)
        analyses = await asyncio.gather(
            *(self._analyze_item(item, context) for item in items)
        )

        selected_tests: List[str] = []
        results: List[Dict[str, Any]] = []

        for entry in analyses:
            item = entry["item"]
            input_type = entry["input_type"]
            task = entry["task"]

            if isinstance(item, (str, Path)) and Path(str(item)).exists():
                safety = self.safety_validator.validate_file(str(item))
                if not safety.get("safe", False):
                    results.append(
                        {
                            "item": item,
                            "input_type": input_type,
                            "task": task,
                            "status": "rejected",
                            "safety": safety,
                        }
                    )
                    continue

            selection = self.pattern_selector.select(
                input_type=input_type,
                task=task,
                preferred_pattern=preferred_pattern,
            )
            for test_file in selection.get("test_files", []):
                if test_file not in selected_tests:
                    selected_tests.append(test_file)

            specialist_output: Any = None
            status = "selected"
            specialist_info = selection.get("specialist", {})
            if execute_specialists and selection.get("found") and specialist_info.get("found"):
                callable_fn = specialist_info.get("agent_callable")
                if callable(callable_fn) or isinstance(callable_fn, SpecialistRef):
                    active_policy = sandbox_policy or self.sandbox_policy
                    active_limits = resource_limits or self.resource_limits
                    timeout_s = getattr(active_limits, "timeout_s", None) if active_limits is not None else None

                    def _invoke_specialist() -> Any:
                        # التحقق من نوع callable_fn
                        if isinstance(callable_fn, SpecialistRef):
                            # تنفيذ عبر subprocess معزول
                            import subprocess
                            import sys
                            import tempfile
                            import json
                            
                            # نموذج سكربت ثابت تماماً (Static) لمنع حقن الكود
                            script_content = '''
import json
import sys
import importlib

try:
    payload = json.loads(sys.stdin.read())
    mod = importlib.import_module(payload["module"])
    cls = getattr(mod, payload["class_name"])
    agent = cls()
    method = getattr(agent, payload["method"])
    
    result = method(payload["item"], task=payload["task"])
    print(json.dumps({"ok": True, "result": result}, ensure_ascii=False, default=str))
except Exception as e:
    print(json.dumps({"ok": False, "error": str(e), "error_type": type(e).__name__}, ensure_ascii=False))
'''
                            
                            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False, encoding='utf-8') as f:
                                f.write(script_content)
                                script_path = f.name
                            
                            try:
                                filtered_env = active_policy.filter_env(dict(os.environ)) if active_policy else dict(os.environ)

                                # إضافة PYTHONPATH المشتق من موقع الحزمة الفعلي لضمان عمل الاستيراد في الـ subprocess
                                try:
                                    import backbone_agents

                                    pkg_root = str(Path(backbone_agents.__file__).resolve().parent.parent)
                                except ModuleNotFoundError:
                                    import azmy.backbone_real as _backbone_real

                                    pkg_root = str(Path(_backbone_real.__file__).resolve().parents[2])
                                filtered_env["PYTHONPATH"] = pkg_root + os.pathsep + filtered_env.get("PYTHONPATH", "")
                                timeout_val = timeout_s if timeout_s is not None else 10.0
                                
                                result = subprocess.run(
                                    [sys.executable, script_path],
                                    input=json.dumps({
                                        "module": callable_fn.module,
                                        "class_name": callable_fn.class_name,
                                        "method": callable_fn.method,
                                        "task": callable_fn.task,
                                        "item": item
                                    }, ensure_ascii=False, default=str),
                                    capture_output=True,
                                    text=True,
                                    timeout=timeout_val,
                                    env=filtered_env,
                                )
                                
                                if result.returncode != 0:
                                    return {"error": result.stderr, "error_type": "ExecutionError"}
                                
                                try:
                                    output = json.loads(result.stdout.strip())
                                    if output.get("ok"):
                                        return output["result"]
                                    else:
                                        return {"error": output.get("error"), "error_type": output.get("error_type")}
                                except json.JSONDecodeError:
                                    return {"error": "Invalid JSON output", "error_type": "ParseError"}
                            
                            except subprocess.TimeoutExpired:
                                return {"error": "timeout", "error_type": "TimeoutError"}
                            finally:
                                try:
                                    os.unlink(script_path)
                                except OSError:
                                    pass
                        else:
                            # استدعاء مباشر — التصفية لا تعمل هنا (المتخصصون closures)
                            # التصفية تعمل فقط في run_sandboxed و workflow_compiler (subprocess)
                            return callable_fn(item)

                    if timeout_s is not None and timeout_s > 0:
                        try:
                            specialist_output = await asyncio.wait_for(
                                asyncio.to_thread(_invoke_specialist),
                                timeout=timeout_s,
                            )
                            status = "completed"
                        except asyncio.TimeoutError:
                            specialist_output = None
                            status = "timed_out"
                    else:
                        specialist_output = _invoke_specialist()
                        status = "completed"
                else:
                    status = "no_callable"
            elif not selection.get("found"):
                status = "unmatched_pattern"

            results.append(
                {
                    "item": item,
                    "input_type": input_type,
                    "task": task,
                    "pattern_name": selection.get("pattern_name"),
                    "specialist_name": specialist_info.get("agent_name"),
                    "pipelines": selection.get("pipelines", []),
                    "output": specialist_output,
                    "status": status,
                }
            )

        gate_report: Optional[Dict[str, Any]] = None
        if run_scoped_tests:
            gate_report = self.test_gate.run_scoped(selected_tests, timeout=scoped_test_timeout)

        healing_report: Optional[Dict[str, Any]] = None
        if healing_candidate and "test_content" in healing_candidate:
            healing_report = self.evaluate_healing_candidate(
                test_content=healing_candidate["test_content"],
                test_filename=healing_candidate.get("test_filename", "test_healing_candidate.py"),
                cleanup=healing_candidate.get("cleanup", True),
            )

        self.make_decision(
            "workflow_completed",
            f"Processed {len(results)} items with {len(selected_tests)} scoped test targets",
            confidence=1.0,
            items_count=len(results),
            scoped_tests_count=len(selected_tests),
        )

        # تسجيل نجاح workflow
        self.health_monitor.record_workflow(success=True)
        
        # تسجيل نجاح workflow
        self.health_monitor.record_workflow(success=True)

        payload: Dict[str, Any] = {
            "status": "ok",
            "health": health,
            "results": results,
            "scoped_tests": selected_tests,
        }
        if gate_report is not None:
            payload["gate_report"] = gate_report
        if healing_report is not None:
            payload["healing_report"] = healing_report
        return payload

    def run_workflow(
        self,
        inputs: Any,
        context: str = "analyze",
        system_state: Optional[Dict[str, Any]] = None,
        preferred_pattern: Optional[str] = None,
        execute_specialists: bool = True,
        run_scoped_tests: bool = False,
        scoped_test_timeout: int = 60,
        healing_candidate: Optional[Dict[str, Any]] = None,
        sandbox_policy: Optional[SandboxPolicy] = None,
        resource_limits: Optional[ResourceLimits] = None,
    ) -> Dict[str, Any]:
        """واجهة متزامنة لتشغيل سير العمل بسهولة."""
        # === AUTO_PATTERN_RUN_WORKFLOW_HOOK ===
        _reg = getattr(self, 'pattern_registry', None) or getattr(self, 'registry', None)
        _pdir = getattr(self, 'project_dir', None)
        _ctx = context or 'analyze'
        _raw_items = inputs
        _seq_items = _raw_items if isinstance(_raw_items, (list, tuple)) else ([_raw_items] if _raw_items is not None else [])
        if _reg is not None:
            for _it in _seq_items:
                _cl = getattr(self, 'classifier', None)
                _itype = _cl.classify(_it) if (_cl is not None and hasattr(_cl, 'classify')) else 'general'
                _auto_scaffold_missing_pattern(_reg, _itype, _ctx, _pdir)
        return asyncio.run(
            self.run_workflow_async(
                inputs=inputs,
                context=context,
                system_state=system_state,
                preferred_pattern=preferred_pattern,
                execute_specialists=execute_specialists,
                run_scoped_tests=run_scoped_tests,
                scoped_test_timeout=scoped_test_timeout,
                healing_candidate=healing_candidate,
                sandbox_policy=sandbox_policy,
                resource_limits=resource_limits,
            )
        )
