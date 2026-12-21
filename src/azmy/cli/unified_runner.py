"""
نقطة الدخول الموحدة الآمنة (Safe Unified Entry Point).
تستدعي المنسق الأصلي من ~/azmy-orchestrator ديناميكياً وتدعم معاملات CLI.
"""

import sys
import argparse
import importlib.util
from pathlib import Path

sys.path.insert(0, str(Path.home() / "systems/backbone/src"))


def load_orchestrator():
    target_path = Path.home() / "azmy-orchestrator" / "core" / "orchestrator.py"
    if not target_path.exists():
        raise FileNotFoundError(f"⚠️ المستودع الأصلي غير موجود: {target_path}")

    spec = importlib.util.spec_from_file_location("azmy_orchestrator_core", target_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["azmy_orchestrator_core"] = module
    spec.loader.exec_module(module)
    return module.AZMYOrchestrator


def run_pipeline(goal: str, compiler: str = "pydantic_ai"):
    print(f"\n🚀 الهدف: {goal}")
    print(f"⚙️ المترجم المطلوب: {compiler}")
    print("-" * 60)
    try:
        Orchestrator = load_orchestrator()
        orch = Orchestrator()

        # تعديل العقد ديناميكياً لطلب المترجم المحدد (محاكاة لاختيار المستخدم)
        # ملاحظة: run_full_pipeline يختار المترجم بناءً على العقد، هنا نعتمد على ذكاء Architect
        result = orch.run_full_pipeline(goal)

        print("-" * 60)
        if result.get("success"):
            print(
                f"✅ النجاح | النمط: {result.get('pattern')} | المترجم: {result.get('compiler')}"
            )
            if result.get("quality"):
                print(f"📊 جودة الكود: {result['quality'].get('score')}/100")
            return True
        else:
            print(f"❌ الفشل: {result.get('error')}")
            return False
    except Exception as e:
        print(f"🚨 خطأ حرج: {type(e).__name__}: {e}")
        return False


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AZMY Ecosystem Unified Runner")
    parser.add_argument("--goal", type=str, required=True, help="الهدف المطلوب تنفيذه")
    parser.add_argument(
        "--compiler", type=str, default="pydantic_ai", help="المترجم المفضل"
    )
    args = parser.parse_args()

    run_pipeline(args.goal, args.compiler)
