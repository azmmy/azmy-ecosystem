"""تكامل نظام الإضافات المتقدم مع الأنوية الخمس.

يوفر:
- build_five_kernels_registry(): بناء سجل مهيأ بالأنوية الخمس
- GatewayAddonBridge: جسر لطلبات البوابة
- CompilerAddonHookRunner: مشغل خطافات المترجم
- RuntimeAddonRunner: مشغل خطافات وقت التشغيل
- TelemetryAddonCollector: جامع قياسات عن بُعد
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from .capabilities import (
    CapabilityVerifier,
    CapabilityViolationError,
    KernelCapability,
    KernelPermissionPolicy,
)
from .isolation import AddonExecutionContext
from .registry import AddonManifest, AddonRegistry


# ═══════════════════════════════════════════════════════════════
# تعريف الأنوية الخمس
# ═══════════════════════════════════════════════════════════════

FIVE_KERNEL_IDS: tuple[str, ...] = (
    "kernel.gateway",
    "kernel.compiler",
    "kernel.registry",
    "kernel.runtime",
    "kernel.telemetry",
)

FIVE_KERNEL_POLICIES: Dict[str, KernelPermissionPolicy] = {
    "kernel.gateway": KernelPermissionPolicy(
        kernel_id="kernel.gateway",
        allowed_capabilities=frozenset({
            KernelCapability.READ_CONTEXT,
            KernelCapability.EMIT_EVENTS,
            KernelCapability.ACCESS_GATEWAY,
            KernelCapability.INVOKE_TOOLS,
        }),
        max_addons=16,
    ),
    "kernel.compiler": KernelPermissionPolicy(
        kernel_id="kernel.compiler",
        allowed_capabilities=frozenset({
            KernelCapability.READ_CONTEXT,
            KernelCapability.EMIT_EVENTS,
            KernelCapability.COMPILE_CODE,
        }),
        max_addons=24,
    ),
    "kernel.registry": KernelPermissionPolicy(
        kernel_id="kernel.registry",
        allowed_capabilities=frozenset({
            KernelCapability.READ_CONTEXT,
            KernelCapability.EMIT_EVENTS,
        }),
        max_addons=12,
    ),
    "kernel.runtime": KernelPermissionPolicy(
        kernel_id="kernel.runtime",
        allowed_capabilities=frozenset({
            KernelCapability.READ_CONTEXT,
            KernelCapability.EMIT_EVENTS,
            KernelCapability.INVOKE_TOOLS,
        }),
        max_addons=20,
    ),
    "kernel.telemetry": KernelPermissionPolicy(
        kernel_id="kernel.telemetry",
        allowed_capabilities=frozenset({
            KernelCapability.READ_CONTEXT,
            KernelCapability.EMIT_EVENTS,
        }),
        max_addons=16,
    ),
}

FIVE_KERNEL_INITIAL_STATES: Dict[str, Dict[str, Any]] = {
    "kernel.gateway": {"stage": "ingress", "audit_enabled": True},
    "kernel.compiler": {"stage": "ir_pipeline", "strict_types": True},
    "kernel.registry": {"stage": "registry_control", "quarantine_strict": True},
    "kernel.runtime": {"stage": "runtime_loop", "isolated_context": True},
    "kernel.telemetry": {"stage": "observability", "sampling": "full"},
}


# ═══════════════════════════════════════════════════════════════
# الدالة الرئيسية: بناء الأنوية الخمس
# ═══════════════════════════════════════════════════════════════

def build_five_kernels_registry() -> AddonRegistry:
    """يبني سجل الإضافات المتقدم مهيأً بالأنوية الخمس وسياساتها وحالاتها المعزولة."""
    verifier = CapabilityVerifier(policies=dict(FIVE_KERNEL_POLICIES))
    registry = AddonRegistry(verifier=verifier)
    
    for kernel_id, state in FIVE_KERNEL_INITIAL_STATES.items():
        registry.set_kernel_state(kernel_id, state)
    
    return registry


# ═══════════════════════════════════════════════════════════════
# الجسور والمشغلات
# ═══════════════════════════════════════════════════════════════

def create_default_addon_registry() -> AddonRegistry:
    """إنشاء سجل افتراضي (للتوافق مع الإصدارات السابقة)."""
    return build_five_kernels_registry()


class GatewayAddonBridge:
    """جسر لتمرير طلبات البوابة عبر kernel.gateway."""
    
    def __init__(self, registry: AddonRegistry, kernel_id: str = "kernel.gateway") -> None:
        self._registry = registry
        self._kernel_id = kernel_id
    
    def dispatch_request(self, addon_id: str, request_payload: Dict[str, Any]) -> Dict[str, Any]:
        try:
            output, ctx = self._registry.execute(
                kernel_id=self._kernel_id,
                addon_id=addon_id,
                payload=request_payload,
            )
            return {
                "allowed": True,
                "result": output,
                "events": ctx.emitted_events,
            }
        except (CapabilityViolationError, PermissionError) as exc:
            return {
                "allowed": False,
                "quarantined": self._registry.is_quarantined(self._kernel_id, addon_id),
                "error": str(exc),
            }


class CompilerAddonHookRunner:
    """مشغل لخطافات المترجم عبر kernel.compiler."""
    
    def __init__(self, registry: AddonRegistry, kernel_id: str = "kernel.compiler") -> None:
        self._registry = registry
        self._kernel_id = kernel_id
    
    def run_pass_hook(
        self, addon_id: str, ir_context: Dict[str, Any]
    ) -> tuple[Any, AddonExecutionContext]:
        return self._registry.execute(
            kernel_id=self._kernel_id,
            addon_id=addon_id,
            payload=ir_context,
        )


class RuntimeAddonRunner:
    """مشغل لخطافات وقت التشغيل عبر kernel.runtime."""
    
    def __init__(self, registry: AddonRegistry, kernel_id: str = "kernel.runtime") -> None:
        self._registry = registry
        self._kernel_id = kernel_id
    
    def execute_hook(
        self, addon_id: str, context: Dict[str, Any]
    ) -> tuple[Any, AddonExecutionContext]:
        return self._registry.execute(
            kernel_id=self._kernel_id,
            addon_id=addon_id,
            payload=context,
        )


class TelemetryAddonCollector:
    """جامع لقياسات عن بُعد عبر kernel.telemetry."""
    
    def __init__(self, registry: AddonRegistry, kernel_id: str = "kernel.telemetry") -> None:
        self._registry = registry
        self._kernel_id = kernel_id
    
    def collect_metric(
        self, addon_id: str, metric_name: str, value: Any
    ) -> tuple[Any, AddonExecutionContext]:
        return self._registry.execute(
            kernel_id=self._kernel_id,
            addon_id=addon_id,
            payload={"metric": metric_name, "value": value},
        )
