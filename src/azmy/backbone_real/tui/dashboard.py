"""Pure-text dashboard: agent status + decision log. No external deps."""
import sys
import time
from typing import Any, Callable, Optional

CLEAR = "\x1b[2J\x1b[H"


def render_events(log: Any, limit: int = 10) -> str:
    """Render the last `limit` events of an EventLog-like object."""
    events = list(log.events())[-limit:] if log is not None else []
    if not events:
        return "Decision log: (empty)"
    lines = [f"Decision log (last {len(events)}):"]
    for e in events:
        data = ", ".join(f"{k}={e.data[k]}" for k in sorted(e.data))
        lines.append(f"  #{e.seq} {e.kind}: {data}")
    return "\n".join(lines)


def render_dashboard(monitor: Any, log: Any = None, limit: int = 10) -> str:
    """Compose monitor dashboard (if any) with the event log."""
    parts = []
    if monitor is not None:
        parts.append(str(monitor.get_dashboard()))
    parts.append(render_events(log, limit))
    return "\n\n".join(parts)


def watch(monitor: Any, log: Any = None, cycles: int = 1,
          interval: float = 1.0, out=None,
          sleep: Callable[[float], None] = time.sleep,
          clear: bool = True) -> None:
    """Redraw the dashboard `cycles` times; sleep/out are injectable."""
    out = out if out is not None else sys.stdout
    for i in range(cycles):
        if clear:
            out.write(CLEAR)
        out.write(render_dashboard(monitor, log) + "\n")
        out.flush()
        if i < cycles - 1:
            sleep(interval)
