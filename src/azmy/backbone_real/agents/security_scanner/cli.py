"""CLI: python -m backbone_agents.agents.security_scanner [root] [--json] [-o file]"""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
from .agent import SecurityScannerAgent


def _exit_code(result: dict) -> int:
    worst = result["summary"]["worst_severity"]
    return {"critical": 2, "high": 1}.get(worst, 0)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="backbone-security-scan",
        description="Read-only security scan. Never writes, never deletes, never chmods.")
    p.add_argument("project_root", nargs="?", default=".")
    p.add_argument("--json", action="store_true")
    p.add_argument("--output", "-o", type=Path, default=None)
    args = p.parse_args(argv)

    result = SecurityScannerAgent(args.project_root).scan()

    if args.output:
        args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        s = result["summary"]
        print(f"== Security scan: {result['project_root']}")
        print(f"   total: {s['total']}  critical: {s['by_severity']['critical']}  "
              f"high: {s['by_severity']['high']}  medium: {s['by_severity']['medium']}  "
              f"low: {s['by_severity']['low']}")
        if not result["findings"]:
            print("   OK: no findings")
        for f in result["findings"]:
            loc = f.get("path") or "?"
            if f.get("line"):
                loc += f":{f['line']}"
            print(f"\n  [{f['severity'].upper()}] {f['title']}")
            print(f"    at       {loc}")
            print(f"    detail   {f['detail']}")
            if f.get("remediation"):
                print(f"    fix      {f['remediation']}")
    return _exit_code(result)


if __name__ == "__main__":
    sys.exit(main())
