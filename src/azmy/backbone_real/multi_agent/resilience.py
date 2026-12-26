"""Timeout + circuit breaker. stdlib only; clock is injectable."""
import threading
import time
from typing import Any, Callable, Dict, Tuple


class CircuitOpen(RuntimeError):
    pass


def call_with_timeout(fn: Callable[..., Any], args: Tuple, timeout: float) -> Any:
    """Run fn(*args); abandon (not kill) it if it exceeds timeout."""
    box: Dict[str, Any] = {}

    def target():
        try:
            box["v"] = fn(*args)
        except Exception as e:
            box["e"] = e

    t = threading.Thread(target=target, daemon=True)
    t.start()
    t.join(timeout)
    if t.is_alive():
        raise TimeoutError(f"no result within {timeout}s")
    if "e" in box:
        raise box["e"]
    return box["v"]


class CircuitBreaker:
    def __init__(self, failure_threshold: int = 3, reset_after: float = 30.0,
                 clock: Callable[[], float] = time.monotonic):
        if failure_threshold < 1:
            raise ValueError("failure_threshold must be >= 1")
        self._thr = failure_threshold
        self._reset = reset_after
        self._clock = clock
        self._fails: Dict[str, int] = {}
        self._opened: Dict[str, float] = {}
        self._trial: Dict[str, bool] = {}

    def state(self, name: str) -> str:
        if name in self._opened:
            if self._clock() - self._opened[name] >= self._reset:
                return "half_open"
            return "open"
        return "closed"

    def allow(self, name: str) -> bool:
        s = self.state(name)
        if s == "closed":
            return True
        if s == "open":
            return False
        if self._trial.get(name):
            return False
        self._trial[name] = True
        return True

    def record_success(self, name: str) -> None:
        self._fails.pop(name, None)
        self._opened.pop(name, None)
        self._trial.pop(name, None)

    def record_failure(self, name: str) -> None:
        self._trial.pop(name, None)
        n = self._fails.get(name, 0) + 1
        self._fails[name] = n
        if n >= self._thr:
            self._opened[name] = self._clock()
