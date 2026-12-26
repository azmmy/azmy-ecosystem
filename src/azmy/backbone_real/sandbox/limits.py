"""Resource limits for sandboxed execution."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class ResourceLimits:
    """Resource constraints for sandboxed subprocess.

    Enforced by runner.py:
    - timeout_s: wall-clock subprocess timeout via subprocess.run(..., timeout=...).
    - cpu_s: soft/hard CPU time limit via resource.setrlimit(RLIMIT_CPU) when available.
    - mem_mb: optional virtual memory limit via resource.setrlimit(RLIMIT_AS) when set.

    Advisory / non-enforced at OS level by runner.py:
    - no_network: metadata flag only; runner.py does not create network namespaces or
      firewall rules to block outbound sockets.

    Safety notes (Lesson 1.71):
    - cpu_s: safe default 60 CPU seconds. Wall-clock sleeps do NOT consume CPU,
      so this never kills idle processes.
    - mem_mb: None by default. Python 3.14 with our import set needs >256MB
      virtual address space just to start. Setting RLIMIT_AS below interpreter
      baseline causes SIGABRT before user code runs. Only set when explicitly
      needed and verified per-platform.
    """

    cpu_s: Optional[int] = 60
    mem_mb: Optional[int] = None
    timeout_s: int = 30
    no_network: bool = False

    def __post_init__(self) -> None:
        if self.timeout_s is not None and self.timeout_s <= 0:
            raise ValueError("timeout_s must be positive")
        if self.cpu_s is not None and self.cpu_s <= 0:
            raise ValueError("cpu_s must be positive")
        if self.mem_mb is not None and self.mem_mb <= 0:
            raise ValueError("mem_mb must be positive")

    def as_dict(self) -> dict:
        return {
            "cpu_s": self.cpu_s,
            "mem_mb": self.mem_mb,
            "timeout_s": self.timeout_s,
            "no_network": self.no_network,
        }
