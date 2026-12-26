"""عرض آخر التتبعات (Logs)."""
from __future__ import annotations
import json
import urllib.request
from typing import Optional


def cmd_logs(api_url: str, limit: int = 20, token: Optional[str] = None) -> int:
    """عرض آخر التتبعات."""
    endpoint = f"{api_url}/api/v1/traces?limit={limit}"
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    
    try:
        req = urllib.request.Request(endpoint, headers=headers)
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read())
        
        print(f"\n🔍 Backbone Agents — Last {limit} Traces")
        print("=" * 100)
        print(f"{'Task ID':<36} {'Duration':<12} {'Status':<12} {'Spans':<8}")
        print("-" * 100)
        
        traces = data.get('traces', [])
        if not traces:
            print("No traces recorded yet.")
        else:
            for t in traces:
                print(f"{t['task_id']:<36} {t['total_duration_ms']}ms{'':<6} {t['status']:<12} {len(t['spans']):<8}")
        
        print("=" * 100)
        return 0
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1
