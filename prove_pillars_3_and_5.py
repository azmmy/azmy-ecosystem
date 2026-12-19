import sys
from pathlib import Path
import importlib.util

sys.path.insert(0, str(Path.home() / "systems/backbone/src"))

def load_module(module_name, repo_folder, class_name):
    target_path = Path.home() / repo_folder / "core" / "__init__.py"
    if not target_path.exists():
        return None
    spec = importlib.util.spec_from_file_location(module_name, target_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return getattr(module, class_name, None)

print("="*70)
print("🛡️ اختبار الركيزة 3: السيادة اللغوية (Arabic-Native Reasoning)")
print("="*70)

ReasoningAdapter = load_module("azmy_reasoning", "azmy-reasoning", "ReasoningAdapter")
if ReasoningAdapter:
    reasoning = ReasoningAdapter()
    
    # اختبار Chain of Thought
    steps = [
        {"content": "تحليل المشكلة", "reasoning": "Understanding the problem", "confidence": 0.9},
        {"content": "الحل المقترح", "reasoning": "Proposing a solution", "confidence": 0.8}
    ]
    result = reasoning.chain_of_thought("مشكلة برمجية", steps)
    
    # التحقق من وجود العربية
    has_arabic = False
    for step in result.get("steps", []):
        step_reasoning = step.get("reasoning", "")
        if any('\u0600' <= c <= '\u06FF' for c in step_reasoning):
            has_arabic = True
            print(f"✅ نجح: تم العثور على reasoning عربي: '{step_reasoning}'")
            break
    
    if not has_arabic:
        print("⚠️  تحذير: لم يتم فرض السيادة اللغوية بشكل كامل")
else:
    print("❌ فشل تحميل ReasoningAdapter")

print("\n" + "="*70)
print("🛡️ اختبار الركيزة 5: الحارس عديم الثقة (Zero-Trust Sentinel)")
print("="*70)

StaticAnalyzer = load_module("azmy_sentinel", "azmy-sentinel", "StaticAnalyzer")
if StaticAnalyzer:
    # اختبار كود خبيث
    malicious_code = """
import os
import subprocess
os.system('rm -rf /')
subprocess.call(['ls', '-la'])
"""
    
    contract = {"agents": [{"role_id": "test", "tools": []}]}
    analyzer = StaticAnalyzer(contract)
    violations = analyzer.analyze(malicious_code)
    
    if violations:
        print(f"✅ نجح الحارس: تم اكتشاف {len(violations)} انتهاكات:")
        for v in violations[:3]:
            print(f"   - {v['type']}: {v['message']}")
    else:
        print("❌ فشل الحارس: لم يتم اكتشاف الانتهاكات")
else:
    print("❌ فشل تحميل StaticAnalyzer")

print("="*70)
