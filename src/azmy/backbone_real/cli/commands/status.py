"""عرض حالة النظام."""
from __future__ import annotations
import json
import urllib.request
from typing import Optional


def cmd_status(api_url: str, token: Optional[str] = None) -> int:
    """عرض ملخص حالة النظام."""
    endpoint = f"{api_url}/api/v1/metrics/system"
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    
    try:
        req = urllib.request.Request(endpoint, headers=headers)
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read())
        
        print("\n🦴 Backbone Agents — System Status")
        print("=" * 50)
        print(f"⏱️  Uptime:        {data['uptime_seconds']}s")
        print(f"🤖 Total Agents:   {data['total_agents']}")
        print(f"✅ Active Agents:  {data['active_agents']}")
        print(f"📊 Total Tasks:    {data['total_tasks']}")
        print(f"❌ Total Errors:   {data['total_errors']}")
        print(f"📈 Error Rate:     {data['error_rate']}%")
        print("=" * 50)
        return 0
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1
