"""عرض مقاسات وكيل محدد."""
from __future__ import annotations
import json
import urllib.request
from typing import Optional


def cmd_metrics(api_url: str, agent_id: str, token: Optional[str] = None) -> int:
    """عرض مقاسات وكيل محدد."""
    endpoint = f"{api_url}/api/v1/metrics/agent/{agent_id}"
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    
    try:
        req = urllib.request.Request(endpoint, headers=headers)
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read())
        
        if 'error' in data:
            print(f"❌ Agent '{agent_id}' not found.")
            return 1
        
        print(f"\n📊 Backbone Agents — Metrics for '{agent_id}'")
        print("=" * 50)
        print(f"✅ Success:      {data['tasks_completed']}")
        print(f"❌ Failed:       {data['tasks_failed']}")
        print(f"📈 Success Rate: {data['success_rate']}%")
        print(f"⏱️  Avg Duration: {data['avg_duration_ms']}ms")
        print(f"🕐 Last Active:  {data['last_active']}")
        print(f"🚨 Errors:       {data['error_counts']}")
        print("=" * 50)
        return 0
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1
