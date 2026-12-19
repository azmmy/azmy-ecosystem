#!/usr/bin/env python3
"""مثال: نظام طبي لتحليل الأشعة"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path.home() / "systems/backbone/src"))
sys.path.insert(0, str(Path.home() / "azmy-orchestrator"))

from core.orchestrator import AZMYOrchestrator

def main():
    o = AZMYOrchestrator()
    result = o.run_full_pipeline("نظام طبي لتحليل الأشعة مع 3 وكلاء")
    
    print("=" * 70)
    print("نظام طبي — النتائج")
    print("=" * 70)
    print(f"نجاح: {result['success']}")
    print(f"جودة: {result['quality']['score']}/10")
    print(f"وكلاء: {len(result['contract']['agents'])}")
    
    for i, agent in enumerate(result['contract']['agents'], 1):
        print(f"  {i}. {agent['role_id']}")
    
    print(f"مجمع: {result['compiler']}")
    print(f"ملفات: {result['files']}")

if __name__ == "__main__":
    main()
