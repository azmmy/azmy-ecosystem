#!/usr/bin/env python3
"""Backbone inventory — thin wrapper around azmy.bridge.capabilities.

All numbers come from detect_capabilities(); nothing hardcoded.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from azmy.bridge.capabilities import detect_capabilities


def main() -> int:
    if len(sys.argv) > 1:
        os.environ["BACKBONE_PATH"] = sys.argv[1]

    caps = detect_capabilities()

    if not caps.found:
        print("⚠️  backbone not found (set BACKBONE_PATH or create azmy.backbone_real symlink)")
    else:
        unique = sorted(
            set(caps.compilers)
            | {a.replace("_compiler", "") for a in caps.framework_adapters}
        )
        print(f"backbone: {caps.root} (via {caps.source})")
        print(f"  compilers:          {len(caps.compilers)}")
        print(f"  framework_adapters: {len(caps.framework_adapters)}")
        print(f"  unique backends:    {len(unique)}")
        print(f"  specialists:        {len(caps.specialists)}")
        print(f"  kernels:            {len(caps.kernels)}")
        print(f"  modules present:    {sum(caps.modules.values())}/{len(caps.modules)}")

    out = Path("docs/backbone_stats.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(caps.to_dict(), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"💾 wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
