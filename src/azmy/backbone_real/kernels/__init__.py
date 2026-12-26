"""Five Kernels architecture with automatic AuditKernel, isolated lazy loading, and pipe invocations."""
from __future__ import annotations

import sys
from importlib import import_module
from typing import Any

from .audit_kernel import AuditKernel
from .base import BaseKernel, IsolationError
from .invocations import AgentInvocation
from .pipes import AddonSpec, AgentPipeManager, pipe_manager

# AuditKernel starts automatically at module import time.
audit_kernel: AuditKernel = AuditKernel(auto_start=True)

_KERNEL_TARGETS: dict[str, tuple[str, str]] = {
    "BrainKernel": (".brain_kernel", "BrainKernel"),
    "VisionKernel": (".vision_kernel", "VisionKernel"),
    "CodeKernel": (".code_kernel", "CodeKernel"),
    "DomainKernel": (".domain_kernel", "DomainKernel"),
}

_instances: dict[str, Any] = {"audit": audit_kernel}

from .semantic_cache import CacheEntry, SemanticCache

from .parallel_executor import ParallelExecutor, ParallelTaskResult, ParallelTaskSpec

from .api_gateway import AgentAPIGateway, GatewayRequest, GatewayResponse

from .addon_registry import AddonIsolationRegistry, IsolatedAddonSpec

__all__ = [
    "AgentBehaviorMonitor",
    "AnomalyRecord",
    "MemoryEntry",
    "SharedAgentMemory",
    "FlowTracer",
    "TraceSpan",
    "STANDARD_ARABIC_ADDONS",
    "register_standard_arabic_addons",
    "AddonSpec",
    "AgentInvocation",
    "AgentPipeManager",
    "AuditKernel",
    "BaseKernel",
    "BrainKernel",
    "CodeKernel",
    "DomainKernel",
    "IsolationError",
    "VisionKernel",
    "audit_kernel",
    "get_kernel",
    "pipe_manager",
    "CacheEntry",
    "SemanticCache",
    "ParallelExecutor",
    "ParallelTaskSpec",
    "ParallelTaskResult",
    "AgentAPIGateway",
    "GatewayRequest",
    "GatewayResponse",
    "AddonIsolationRegistry",
    "IsolatedAddonSpec",
]


def get_kernel(name: str) -> Any:
    """Lazily instantiates and returns a kernel by name ('audit', 'brain', 'vision', 'code', 'domain')."""
    key = name.lower()
    if key == "audit":
        return audit_kernel
    if key in _instances:
        return _instances[key]

    class_map = {
        "brain": "BrainKernel",
        "vision": "VisionKernel",
        "code": "CodeKernel",
        "domain": "DomainKernel",
    }
    cls_name = class_map.get(key)
    if cls_name is None:
        raise KeyError(f"Unknown kernel: {name!r}")

    kernel_cls = getattr(sys.modules[__name__], cls_name)
    inst = kernel_cls()
    _instances[key] = inst
    audit_kernel.record("lifecycle", f"load_kernel:{key}", "ok", f"class={cls_name}")
    return inst


def __getattr__(name: str) -> Any:
    target = _KERNEL_TARGETS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    mod_name, attr_name = target
    mod = import_module(mod_name, package=__name__)
    val = getattr(mod, attr_name)
    globals()[name] = val
    audit_kernel.record("lazy_import", name, "ok", f"module={mod_name}")
    return val

from .arabic_registry import STANDARD_ARABIC_ADDONS, register_standard_arabic_addons

from .flow_tracer import FlowTracer, TraceSpan

from .shared_memory import MemoryEntry, SharedAgentMemory

from .behavior_monitor import AgentBehaviorMonitor, AnomalyRecord
