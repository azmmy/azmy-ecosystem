"""أمر bba cache — عرض إحصائيات ومسح الذاكرة الدلالية."""
from __future__ import annotations
import json


def cmd_cache(action: str = "stats") -> int:
    try:
        from backbone_agents.cache.semantic_cache import get_semantic_cache
        cache = get_semantic_cache()
        if action == "stats":
            stats = cache.stats()
            print("=" * 50)
            print("🧠 Semantic Cache Stats")
            print("=" * 50)
            print(json.dumps(stats, indent=2, ensure_ascii=False))
            print()
            print(f"   Size: {stats.get('size', 0)}/{stats.get('max_size', 0)}")
            print(f"   Hit Rate: {stats.get('hit_rate', 0)}%")
            print(f"   Hits: {stats.get('hits', 0)} | Misses: {stats.get('misses', 0)}")
            return 0
        elif action == "clear":
            cache.clear()
            print("✅ Semantic Cache cleared")
            return 0
        elif action == "list":
            entries = cache.entries()
            print(f"📋 {len(entries)} entries:")
            for e in entries[:10]:
                print(f"   - {e.get('query', '?')[:40]} | hits={e.get('hits', 0)}")
            return 0
        else:
            print(f"❌ Unknown action: {action}")
            return 1
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1
