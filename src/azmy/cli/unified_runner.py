"""
نقطة الدخول الموحدة الآمنة (Safe Unified Entry Point).
تستدعي المنسق الأصلي من ~/azmy-orchestrator ديناميكياً دون تكرار الكود.
"""
import sys
import importlib.util
from pathlib import Path

# إضافة مسار backbone للنواة
sys.path.insert(0, str(Path.home() / "systems/backbone/src"))

def load_orchestrator():
    """تحميل AZMYOrchestrator من ~/azmy-orchestrator/core/orchestrator.py"""
    target_path = Path.home() / "azmy-orchestrator" / "core" / "orchestrator.py"
    if not target_path.exists():
        raise FileNotFoundError(f"⚠️ المستودع الأصلي غير موجود: {target_path}")
    
    spec = importlib.util.spec_from_file_location("azmy_orchestrator_core", target_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["azmy_orchestrator_core"] = module
    spec.loader.exec_module(module)
    return module.AZMYOrchestrator

def run_ecosystem_pipeline(goal: str):
    """تنفيذ دورة حياة كاملة باستخدام المكونات الأصلية."""
    print(f"🚀 بدء المعالجة للهدف: {goal}")
    print("-" * 60)
    
    try:
        # 1. تحميل المنسق الأصلي (AZMYOrchestrator)
        print("📦 جاري تحميل AZMYOrchestrator من ~/azmy-orchestrator...")
        Orchestrator = load_orchestrator()
        orch = Orchestrator()
        print("✅ تم تحميل المنسق بنجاح.")
        
        # 2. تنفيذ الخطوط الأنابيب الكاملة (عقد -> تجميع -> تقييم -> تعلم)
        print("⚙️ جاري تنفيذ run_full_pipeline...")
        result = orch.run_full_pipeline(goal)
        
        # 3. عرض النتيجة
        print("-" * 60)
        if result.get("success"):
            print(f"✅ نجح التنفيذ.")
            print(f"   ├─ النمط المستخدم: {result.get('pattern')}")
            print(f"   ├─ المترجم: {result.get('compiler')}")
            print(f"   ├─ المخرجات في: {result.get('output_dir')}")
            if result.get("quality"):
                print(f"   └─ درجة جودة الكود: {result['quality'].get('score')}/100")
        else:
            print(f"❌ فشل التنفيذ: {result.get('error')}")
            
        return result
        
    except Exception as e:
        print(f"🚨 خطأ حرج أثناء التنفيذ: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        return {"success": False, "error": str(e)}

if __name__ == "__main__":
    # مثال تشغيلي
    test_goal = "إنشاء وكيل ذكي لتحليل العقود القانونية باستخدام pydantic_ai"
    run_ecosystem_pipeline(test_goal)
