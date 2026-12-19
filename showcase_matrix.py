#!/usr/bin/env python3
"""
مصفوفة العرض التوضيحي لقدرات باكبون عبر عزمي ايكوسيستم.
تثبت تعدد المجالات، تعدد المترجمات، وتعدد أنماط الوكلاء.
"""
import sys
import subprocess
from pathlib import Path

sys.path.insert(0, str(Path.cwd() / "src"))

# مصفوفة السيناريوهات لإثبات التعددية
SCENARIOS = [
    {
        "domain": "القانون (Legal)",
        "goal": "إنشاء وكيل لتحليل بنود عقود الإيجار التجارية واستخراج المخاطر.",
        "compiler": "pydantic_ai",
        "expected_pattern": "sequential"
    },
    {
        "domain": "الطب (Medical)",
        "goal": "تحليل أعراض مرضى افتراضيين وتصنيفها إلى حالات طارئة أو عادية مع توصيات أولية.",
        "compiler": "langgraph",
        "expected_pattern": "router"
    },
    {
        "domain": "المالية (Financial)",
        "goal": "مقارنة بين ثلاثة خيارات استثمارية بناءً على العائد والمخاطرة وتقديم توصية مرقمة.",
        "compiler": "crewai",
        "expected_pattern": "debate"
    },
    {
        "domain": "المحتوى والتعليم (Content)",
        "goal": "توليد خطة دراسية مكثفة لتعلم أساسيات الأمن السيبراني في أسبوع واحد.",
        "compiler": "smolagents",
        "expected_pattern": "sequential"
    }
]

def main():
    print("=" * 70)
    print("🌟 عرض قدرات باكبون المتعددة عبر عزمي ايكوسيستم 🌟")
    print("=" * 70)
    
    results = []
    runner_path = Path("src/azmy/cli/unified_runner.py")
    
    for i, scenario in enumerate(SCENARIOS, 1):
        print(f"\n[{i}/4] اختبار مجال: {scenario['domain']}")
        print(f"    المترجم: {scenario['compiler']} | النمط المتوقع: {scenario['expected_pattern']}")
        
        cmd = [
            sys.executable, str(runner_path),
            "--goal", scenario['goal'],
            "--compiler", scenario['compiler']
        ]
        
        # تنفيذ السيناريو
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        # تحليل النتيجة بشكل مبسط للعرض
        if "✅ النجاح" in result.stdout:
            status = "✅ ناجح"
            # استخراج اسم المترجم الفعلي من المخرجات
            actual_compiler = "غير محدد"
            for line in result.stdout.split('\n'):
                if "المترجم:" in line:
                    actual_compiler = line.split("المترجم:")[-1].strip().split('|')[0].strip()
            results.append({"domain": scenario['domain'], "status": status, "compiler": actual_compiler})
        else:
            status = "❌ فشل"
            results.append({"domain": scenario['domain'], "status": status, "compiler": scenario['compiler']})
            print(f"    [خطأ]: {result.stdout[-200:] if result.stdout else result.stderr[-200:]}")

    # طباعة الملخص النهائي
    print("\n" + "=" * 70)
    print("📊 الملخص النهائي لقدرات النظام:")
    print("=" * 70)
    print(f"{'المجال':<20} | {'الحالة':<10} | {'المترجم المستخدم فعلياً'}")
    print("-" * 70)
    for r in results:
        print(f"{r['domain']:<20} | {r['status']:<10} | {r['compiler']}")
    print("=" * 70)
    
    success_count = sum(1 for r in results if r['status'] == "✅ ناجح")
    print(f"🎯 النتيجة الإجمالية: {success_count} من {len(results)} سيناريوهات نجحت بنجاح.")
    if success_count >= 3:
        print("🏆 باكبون أثبت تعدد وظائفه وقدرته على التكيف الديناميكي عبر عزمي ايكوسيستم.")

if __name__ == "__main__":
    main()
