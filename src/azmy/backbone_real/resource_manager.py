"""Adaptive Resource Manager — v8.5 (Offline-First, Rule 86).

Routes execution between local_edge and cloud_api based on IR execution_mode:

1. offline_strict=True -> local_edge (never probes).
2. primary="local_edge" -> local_edge (never probes).
3. primary="cloud_api" -> cloud_api (trusts IR; never probes). If cloud is
   unreachable, that's a runtime error at execution time -- NOT a silent
   fallback. Rule 79: the function name matches the function.
4. primary="hybrid" + fallback="cloud_if_available" -> probe once (cached),
   route accordingly. This is the ONLY path that probes the network, and
   only because the IR explicitly requested it.
5. Anything else -> local_edge (safe default).

Philosophy (Rule 86): the brain does not silently probe the network.
The IR (contract) is the source of truth. Cloud failure is surfaced,
not masked with a silent fallback.

Usage:
    from backbone_agents.resource_manager import route_execution
    target = route_execution(ir)
    # target: "local_edge" | "cloud_api"
"""
from __future__ import annotations
import os
import socket
import time
from .crypto import verify_contract


# ---- Network probe: cached, non-mutating ----
_PROBE_CACHE: tuple[float, bool] | None = None
_PROBE_TTL = 30.0  # seconds
_DEFAULT_TARGET = "8.8.8.8"
_DEFAULT_TIMEOUT = 0.5  # seconds


def is_network_available(timeout: float = _DEFAULT_TIMEOUT) -> bool:
    """Check network availability via TCP connect to BACKBONE_PROBE_TARGET:53.

    - Cached for _PROBE_TTL seconds (default 30s) to avoid repeated probes.
    - Does NOT mutate socket.setdefaulttimeout (no global state).
    - Target configurable via BACKBONE_PROBE_TARGET env var (default 8.8.8.8).
    - Only called when IR explicitly requests cloud_if_available fallback.
    """
    global _PROBE_CACHE
    now = time.monotonic()
    if _PROBE_CACHE is not None:
        cached_ts, cached_val = _PROBE_CACHE
        if (now - cached_ts) < _PROBE_TTL:
            return cached_val

    target = os.getenv("BACKBONE_PROBE_TARGET", _DEFAULT_TARGET)
    try:
        sock = socket.create_connection((target, 53), timeout=timeout)
        sock.close()
        result = True
    except (OSError, socket.timeout):
        result = False

    _PROBE_CACHE = (now, result)
    return result


def reset_probe_cache() -> None:
    """Clear the cached probe result (for testing)."""
    global _PROBE_CACHE
    _PROBE_CACHE = None


def route_execution(ir, contract_dict: dict | None = None) -> str:
    """Route execution based on IR execution_mode.

    Returns:
        "local_edge" | "cloud_api"
    """
    # --- Phase 3 Security: Cryptographic Verification ---
    pub_key = os.getenv("BACKBONE_PUBLIC_KEY")
    if pub_key and contract_dict:
        sig = contract_dict.get("signature")
        if not sig or not verify_contract(contract_dict, sig, pub_key):
            raise ValueError("Contract signature invalid or missing. Routing denied.")
    # ---------------------------------------------------

    em = ir.execution_mode

    # 1. offline_strict=True -> local_edge (no probe)
    if em.offline_strict:
        return "local_edge"

    # 2. primary=local_edge -> local_edge (no probe)
    if em.primary == "local_edge":
        return "local_edge"

    # 3. primary=cloud_api -> cloud_api (trust IR; no probe)
    if em.primary == "cloud_api":
        return "cloud_api"

    # 4. primary=hybrid -> probe ONLY if IR explicitly requests cloud_if_available
    if em.primary == "hybrid":
        if em.fallback == "cloud_if_available" and is_network_available():
            return "cloud_api"
        return "local_edge"

    # 5. default -> local_edge (safe)
    return "local_edge"
