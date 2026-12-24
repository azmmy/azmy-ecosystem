"""
منفذ صارم مع إصلاح ذاتي (Strict Healing Runner).
يُجبر النظام على الالتزام بالمترجم المطلوب، ويُصلح الكود ذاتياً عند الفشل.
"""

import importlib.util
import sys
from pathlib import Path
from typing import Any, Dict, Optional

sys.path.insert(0, str(Path.home() / "systems/backbone/src"))


def load_orchestrator():
    target_path = Path.home() / "azmy-orchestrator" / "core" / "orchestrator.py"
    if not target_path.exists():
        return None
    spec = importlib.util.spec_from_file_location("azmy_orchestrator_core", target_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["azmy_orchestrator_core"] = module
    spec.loader.exec_module(module)
    return module.AZMYOrchestrator


def validate_compiler_compliance(code: str, required_compiler: str) -> bool:
    """التحقق الصارم من التزام الكود بالمترجم المطلوب."""
    compliance_map = {
        "langgraph": ["from langgraph", "import langgraph", "StateGraph"],
        "pydantic_ai": ["from pydantic_ai", "import pydantic_ai", "Agent("],
        "crewai": ["from crewai", "import crewai", "Agent", "Task", "Crew"],
        "smolagents": ["from smolagents", "import smolagents", "CodeAgent"],
        "autogen": ["from autogen", "import autogen", "ConversableAgent"],
    }

    keywords = compliance_map.get(required_compiler.lower(), [])
    if not keywords:
        return True  # إذا لم نعرف المترجم، نمرره

    # يجب أن يحتوي الكود على واحد على الأقل من الكلمات المفتاحية
    return any(keyword in code for keyword in keywords)


class StrictHealingRunner:
    def __init__(self):
        orch_class = load_orchestrator()
        self.orchestrator = orch_class() if orch_class else None
        self.max_retries = 3

    def execute_with_enforcement(
        self, goal: str, required_compiler: str
    ) -> dict[str, Any]:
        print(f"\n{'=' * 70}")
        print(f"🎯 الهدف: {goal}")
        print(f"⚙️ المترجم المطلوب (إلزامي): {required_compiler}")
        print(f"{'=' * 70}")

        if not self.orchestrator:
            return {"success": False, "error": "Orchestrator not loaded"}

        current_goal = goal
        attempt = 1

        while attempt <= self.max_retries:
            print(f"\n🔄 المحاولة {attempt} من {self.max_retries}...")

            try:
                # 1. التنفيذ
                result = self.orchestrator.run_full_pipeline(current_goal)

                if not result.get("success"):
                    print(f"❌ فشل التنفيذ الأساسي: {result.get('error')}")
                    return result

                # 2. قراءة الكود المُولد للتحقق
                output_dir = result.get("output_dir")
                generated_code = ""
                if output_dir:
                    for file in Path(output_dir).glob("*.py"):
                        generated_code += file.read_text(encoding="utf-8")

                # 3. التحقق الصارم من الالتزام بالمترجم
                is_compliant = validate_compiler_compliance(
                    generated_code, required_compiler
                )

                if is_compliant:
                    print(f"✅ نجاح: الكود يلتزم تماماً بـ {required_compiler}")
                    result["healing_attempts"] = attempt - 1
                    return result
                else:
                    print(
                        f"⚠️ انتهاك العقد: الكود المُولد لا يحتوي على بصمات {required_compiler}"
                    )
                    print("🛠️ تفعيل حلقة الإصلاح الذاتي (Self-Healing)...")

                    # 4. تعديل الهدف لإجبار المهندسين المعماريين على التصحيح
                    current_goal = f"""
                    [تنبيه حرج: فشل التحقق السابق]
                    الهدف الأصلي: {goal}
                    الخطأ: الكود المُولد سابقاً لم يستخدم {required_compiler}.
                    الأمر الإلزامي: يجب أن يستخدم الكود مكتبة {required_compiler} حصراً. 
                    تأكد من وجود استيراد (import) واضح لـ {required_compiler} في بداية الكود.
                    أعد توليد الكود الآن بتصحيح هذا الخطأ فقط.
                    """
                    attempt += 1

            except Exception as e:
                print(f"🚨 خطأ غير متوقع: {e}")
                attempt += 1

        print(
            f"\n❌ فشل نهائي: لم يتمكن النظام من الالتزام بـ {required_compiler} بعد {self.max_retries} محاولات."
        )
        return {
            "success": False,
            "error": f"Failed to enforce {required_compiler} after {self.max_retries} retries",
        }


if __name__ == "__main__":
    runner = StrictHealingRunner()

    # اختبار صارم: نطلب langgraph بشكل إلزامي
    print("\n🔬 اختبار فرض المترجم + الإصلاح الذاتي:")
    runner.execute_with_enforcement(
        goal="تحليل أعراض مريض يعاني من صداع مزمن وتصنيفه",
        required_compiler="langgraph",
    )

    # اختبار صارم آخر: نطلب crewai بشكل إلزامي
    print("\n🔬 اختبار فرض المترجم + الإصلاح الذاتي (CrewAI):")
    runner.execute_with_enforcement(
        goal="مقارنة بين ثلاثة خيارات استثمارية وتقديم توصية",
        required_compiler="crewai",
    )
