#!/usr/bin/env python3
"""مثال: Content Creator — كتابة سكريبت فيديو"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path.home() / "systems/backbone/src"))
sys.path.insert(0, str(Path.home() / "azmy-content-creator"))

from core.adapter import ContentCreatorAdapter

def main():
    adapter = ContentCreatorAdapter()
    result = adapter.generate_script("الذكاء الاصطناعي في التعليم", style="reels")
    
    if "error" in result:
        print(f"خطأ: {result['error']}")
    else:
        print("=" * 70)
        print("Content Creator — النتائج")
        print("=" * 70)
        print(f"نجاح: {result['success']}")
        print(f"سكريبت:\n{result['script'][:500]}")
        print(f"مدة: {result.get('duration_sec', 30)} ثانية")

if __name__ == "__main__":
    main()
