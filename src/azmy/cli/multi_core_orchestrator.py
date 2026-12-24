"""
منسق الأنوية المتعددة (Multi-Core Orchestrator).
يختار النواة المناسبة ديناميكياً ويستعلم من LearningEngine.
"""

import importlib.util
import sys
from pathlib import Path
from typing import Any, Dict

sys.path.insert(0, str(Path.home() / "systems/backbone/src"))


def load_orchestrator():
    """تحميل AZMYOrchestrator مباشرة من orchestrator.py"""
    target_path = Path.home() / "azmy-orchestrator" / "core" / "orchestrator.py"
    if not target_path.exists():
        print(f"⚠️ الملف غير موجود: {target_path}")
        return None

    try:
        spec = importlib.util.spec_from_file_location(
            "azmy_orchestrator_core", target_path
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules["azmy_orchestrator_core"] = module
        spec.loader.exec_module(module)
        print("✅ تم تحميل AZMYOrchestrator بنجاح")
        return module.AZMYOrchestrator
    except Exception as e:
        print(f"❌ خطأ أثناء تحميل AZMYOrchestrator: {e}")
        return None


def load_learning_engine():
    """تحميل LearningEngine باستخدام import عادي بعد إضافة المسار"""
    learning_path = Path.home() / "azmy-learning"
    if not learning_path.exists():
        print(f"⚠️ المسار غير موجود: {learning_path}")
        return None

    # إضافة المسار إلى sys.path
    if str(learning_path) not in sys.path:
        sys.path.insert(0, str(learning_path))

    try:
        # استخدام import عادي بدلاً من importlib
        from core.learning_engine import LearningEngine

        print("✅ تم تحميل LearningEngine بنجاح")
        return LearningEngine
    except Exception as e:
        print(f"❌ خطأ أثناء تحميل LearningEngine: {e}")
        return None


class MultiCoreOrchestrator:
    """منسق يختار النواة المناسبة ويستعلم من التعلم."""

    def __init__(self):
        print("\n🏗️ تهيئة MultiCoreOrchestrator...")

        # تحميل المكونات
        self.orchestrator_class = load_orchestrator()
        self.learning_engine_class = load_learning_engine()

        print("\n📊 حالة التحميل:")
        print(f"   - Orchestrator: {'✅' if self.orchestrator_class else '❌'}")
        print(f"   - LearningEngine: {'✅' if self.learning_engine_class else '❌'}")

        self.orchestrator = (
            self.orchestrator_class() if self.orchestrator_class else None
        )
        self.learning = (
            self.learning_engine_class() if self.learning_engine_class else None
        )

        # تصنيف الأهداف إلى أنوية (عربي + إنجليزي)
        self.core_mapping = {
            "طبي": "brain",
            "طبية": "brain",
            "تشخيص": "brain",
            "أعراض": "brain",
            "مريض": "brain",
            "علاج": "brain",
            "مرض": "brain",
            "قانوني": "brain",
            "قانونية": "brain",
            "عقد": "brain",
            "عقود": "brain",
            "مالي": "brain",
            "مالية": "brain",
            "استثمار": "brain",
            "بنك": "brain",
            "medical": "brain",
            "legal": "brain",
            "financial": "brain",
            "صورة": "vision",
            "صور": "vision",
            "أشعة": "vision",
            "رؤية": "vision",
            "بصري": "vision",
            "بصرية": "vision",
            "كاميرا": "vision",
            "image": "vision",
            "photo": "vision",
            "vision": "vision",
            "برمجة": "code",
            "كود": "code",
            "بيانات": "code",
            "تحليل بيانات": "code",
            "خوارزمية": "code",
            "سكريبت": "code",
            "code": "code",
            "data": "code",
            "programming": "code",
            "أمن": "audit",
            "أمني": "audit",
            "أمان": "audit",
            "ثغرة": "audit",
            "تدقيق": "audit",
            "امتثال": "audit",
            "مراجعة أمنية": "audit",
            "security": "audit",
            "audit": "audit",
            "compliance": "audit",
        }
        print("✅ اكتملت التهيئة\n")

    def _detect_core(self, goal: str) -> str:
        """اختيار النواة المناسبة بناءً على الكلمات المفتاحية."""
        goal_lower = goal.lower()
        for keyword, core in self.core_mapping.items():
            if keyword in goal_lower:
                return core
        return "brain"

    def _get_learning_recommendation(self, domain: str) -> dict[str, Any]:
        """استعلام LearningEngine عن أفضل نمط تاريخي."""
        if not self.learning:
            return {}

        try:
            rec = self.learning.recommend(domain)
            if isinstance(rec, dict):
                best_pattern = rec.get("best_pattern", {})
                if isinstance(best_pattern, dict):
                    return {
                        "pattern": best_pattern.get("pattern", "N/A"),
                        "confidence": best_pattern.get("success_rate", 0.0),
                        "total_uses": best_pattern.get("total_uses", 0),
                    }
                return {
                    "pattern": str(best_pattern),
                    "confidence": 0.0,
                    "total_uses": 0,
                }
            return {}
        except Exception as e:
            print(f"⚠️ خطأ في استعلام التعلم: {e}")
            return {}

    def execute_with_intelligence(self, goal: str) -> dict[str, Any]:
        """تنفيذ ذكي: اختيار نواة + استعلام تعلم + تنفيذ."""
        print(f"\n{'=' * 70}")
        print(f"🎯 الهدف: {goal}")
        print(f"{'=' * 70}")

        # 1. اختيار النواة
        selected_core = self._detect_core(goal)
        print(f"🧠 النواة المختارة: {selected_core}")

        # 2. استعلام التعلم
        learning_rec = self._get_learning_recommendation(selected_core)
        if learning_rec and learning_rec.get("total_uses", 0) > 0:
            print(f"📚 توصية التعلم: النمط {learning_rec.get('pattern')}")
            print(f"   نسبة الثقة: {learning_rec.get('confidence', 0):.1%}")
            print(f"   عدد الاستخدامات السابقة: {learning_rec.get('total_uses')}")
        else:
            print("📚 لا توجد توصيات تعلم سابقة (أول تشغيل لهذا المجال)")

        # 3. التنفيذ عبر المنسق الأصلي
        if not self.orchestrator:
            print("❌ Orchestrator غير محمّل")
            return {"success": False, "error": "Orchestrator not loaded"}

        print("\n⚙️ جاري التنفيذ عبر AZMYOrchestrator...")
        try:
            result = self.orchestrator.run_full_pipeline(goal)
            print("✅ اكتمل التنفيذ")
        except Exception as e:
            print(f"🚨 خطأ أثناء التنفيذ: {type(e).__name__}: {e}")
            import traceback

            traceback.print_exc()
            return {"success": False, "error": str(e)}

        # 4. تسجيل النتيجة في LearningEngine
        if self.learning and result.get("success"):
            try:
                self.learning.ingest(
                    {
                        "goal": goal,
                        "domain": selected_core,
                        "pattern": result.get("pattern", "sequential"),
                        "tools": [],
                        "status": "success",
                        "healing_attempts": 0,
                        "final_version": result.get("version", "1.0"),
                    }
                )
                print("✅ تم تسجيل النجاح في LearningEngine")
            except Exception as e:
                print(f"⚠️ فشل التسجيل في LearningEngine: {e}")

        # 5. عرض النتيجة
        print(f"\n{'─' * 70}")
        if result.get("success"):
            print(
                f"✅ النجاح | النمط: {result.get('pattern')} | المترجم: {result.get('compiler')}"
            )
            print(f"📁 المخرجات: {result.get('output_dir')}")
            if result.get("quality"):
                print(f"📊 جودة الكود: {result['quality'].get('score')}/100")
        else:
            print(f"❌ الفشل: {result.get('error')}")
        print(f"{'=' * 70}\n")

        return result


if __name__ == "__main__":
    mco = MultiCoreOrchestrator()

    print("\n" + "🔬 اختبار 1: طبي (يجب أن يختار brain)")
    mco.execute_with_intelligence("تحليل أعراض مريض يعاني من صداع مزمن")

    print("\n" + "👁️ اختبار 2: صورة (يجب أن يختار vision)")
    mco.execute_with_intelligence("تحليل صورة أشعة صدر لاكتشاف التهاب رئوي")

    print("\n" + "⚖️ اختبار 3: قانوني (يجب أن يختار brain)")
    mco.execute_with_intelligence("مراجعة عقد إيجار تجاري")
