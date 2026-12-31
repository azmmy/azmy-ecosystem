"""عرض قائمة الوكلاء ومقاساتهم."""
from __future__ import annotations
import json
import urllib.request
from typing import Optional


def cmd_agents(api_url: str, token: Optional[str] = None) -> int:
    """عرض قائمة الوكلاء."""
    endpoint = f"{api_url}/api/v1/metrics/agents"
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        req = urllib.request.Request(endpoint, headers=headers)
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read())

        print("\n🤖 Backbone Agents — Agent List")
        print("=" * 80)
        print(f"{'ID':<20} {'Success':<10} {'Failed':<10} {'Rate':<10} {'Avg(ms)':<10}")
        print("-" * 80)

        if not data:
            print("No agents registered yet.")
        else:
            for agent_id, metrics in data.items():
                print(
                f"{agent_id:<20} {metrics['tasks_completed']:<10} "
                f"{metrics['tasks_failed']:<10} {metrics['success_rate']}%{'':<5} "
                f"{metrics['avg_duration_ms']:<10}"
            )

        print("=" * 80)
        return 0
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1
