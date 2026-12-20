import sys, time
from pathlib import Path
sys.path.insert(0, str(Path.home() / "systems/backbone/src"))
sys.path.insert(0, str(Path.home() / "azmy-orchestrator"))
from core.orchestrator import AZMYOrchestrator
o = AZMYOrchestrator()
start = time.perf_counter()
res = o.run_full_pipeline("نظام طبي")
ms = (time.perf_counter() - start) * 1000
print(f"Time: {ms:.2f} ms")
print(f"Quality: {res.get('quality', {}).get('score')}/10")
