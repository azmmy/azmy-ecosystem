#!/usr/bin/env python3
"""مثال: نظام قانوني لتحليل العقود"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path.home() / "systems/backbone/src"))
sys.path.insert(0, str(Path.home() / "azmy-orchestrator"))

from core.orchestrator import AZMYOrchestrator

def main():
    o = AZMYOrchestrator()
    result = o.run_full_pipeline("نظام قانوني لتحليل العقود")
    
    print("=" * 70)
    print("نظام قانوني — النتائج")
    print("=" * 70)
    print(f"نجاح: {result['success']}")
    print(f"جودة: {result['quality']['score']}/10")
    print(f"وكلاء: {len(result['contract']['agents'])}")

if __name__ == "__main__":
    main()
