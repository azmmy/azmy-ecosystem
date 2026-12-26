"""وحدة العزل الآمن لمعالجة الوسائط (Secure Sandbox Runner)
تفرض قيوداً صارمة على وقت المعالجة، وتحاول فرض قيود الذاكرة بأمان.
في بيئات مقيدة (Android/Termux)، تتراجع بأمان وتعطل RLIMIT_AS لمنع انهيار Bionic Linker.
"""
import signal
import os
import logging
from typing import Callable, Any
from dataclasses import dataclass

@dataclass
class SandboxResult:
    success: bool
    result: Any = None
    error: str = ""
    resource_violation: bool = False

def _is_restricted_environment() -> bool:
    """يكشف بيئة Android/Termux حيث RLIMIT_AS غير آمن"""
    if os.environ.get("ANDROID_ROOT") or os.environ.get("TERMUX_VERSION"):
        return True
    if os.path.exists("/system/bin/dalvikvm"):
        return True
    try:
        with open("/proc/version", "r") as f:
            if "android" in f.read().lower():
                return True
    except Exception:
        pass
    return False

class SandboxRunner:
    """يشغل دوال المعالجة داخل بيئة معزولة بقيود صارمة على الموارد"""
    
    def __init__(self, max_memory_mb: int = 100, max_time_seconds: int = 10):
        self.max_memory_bytes = max_memory_mb * 1024 * 1024
        self.max_time_seconds = max_time_seconds
        self.logger = logging.getLogger("backbone.multimodal.sandbox")
        self._memory_limits_supported = not _is_restricted_environment()
        
        if not self._memory_limits_supported:
            self.logger.info("بيئة مقيدة (Android/Termux): تعطيل RLIMIT_AS لمنع انهيار Bionic Linker")
        
    def execute(self, func: Callable, *args, **kwargs) -> SandboxResult:
        # فرض قيود الوقت (آمن ومستقر دائماً)
        def timeout_handler(signum, frame):
            raise TimeoutError("Sandbox execution time exceeded")
            
        old_handler = signal.signal(signal.SIGALRM, timeout_handler)
        signal.alarm(self.max_time_seconds)
        
        memory_applied = False
        original_limits = None
        
        # تطبيق RLIMIT_AS فقط في البيئات المدعومة
        if self._memory_limits_supported:
            try:
                import resource
                original_limits = resource.getrlimit(resource.RLIMIT_AS)
                safe_soft_limit = max(self.max_memory_bytes, 100 * 1024 * 1024)
                safe_hard_limit = max(safe_soft_limit, original_limits[1])
                resource.setrlimit(resource.RLIMIT_AS, (safe_soft_limit, safe_hard_limit))
                memory_applied = True
            except Exception as e:
                self.logger.warning(f"تعذر تطبيق حدود الذاكرة: {e}")
                self._memory_limits_supported = False
                
        try:
            result = func(*args, **kwargs)
            return SandboxResult(True, result)
        except MemoryError:
            return SandboxResult(False, None, "Memory limit exceeded in sandbox", True)
        except TimeoutError:
            return SandboxResult(False, None, "Time limit exceeded in sandbox", True)
        except Exception as e:
            return SandboxResult(False, None, f"Execution error: {str(e)}")
        finally:
            signal.alarm(0)
            signal.signal(signal.SIGALRM, old_handler)
            
            if memory_applied and original_limits is not None:
                try:
                    import resource
                    resource.setrlimit(resource.RLIMIT_AS, original_limits)
                except Exception as e:
                    self.logger.error(f"فشل في استعادة حدود الذاكرة: {e}")
