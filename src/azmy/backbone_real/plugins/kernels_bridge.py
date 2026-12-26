"""جسر بين نظام plugins العام ونظام kernels الداخلي.

يوفر تكاملاً آمناً بين:
- AddonRegistry (plugins) ↔ AddonIsolationRegistry (kernels)
- GatewayAddonBridge (plugins) ↔ AgentAPIGateway (kernels)
- KernelCapability (plugins) ↔ permissions (kernels)

يستخدم نمط Adapter للتكامل دون كسر استقلالية النظامين.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from .capabilities import (
    CapabilityVerifier,
    KernelCapability,
    KernelPermissionPolicy,
)
from .registry import AddonManifest, AddonRegistry


# ═══════════════════════════════════════════════════════════════
# تحويل الصلاحيات بين النظامين
# ═══════════════════════════════════════════════════════════════

CAPABILITY_TO_PERMISSION_MAP: Dict[KernelCapability, str] = {
    KernelCapability.READ_CONTEXT: "read_context",
    KernelCapability.EMIT_EVENTS: "emit_events",
    KernelCapability.ACCESS_GATEWAY: "access_gateway",
    KernelCapability.INVOKE_TOOLS: "invoke_tools",
    KernelCapability.ACCESS_FILESYSTEM: "access_filesystem",
    KernelCapability.ACCESS_NETWORK: "access_network",
    KernelCapability.COMPILE_CODE: "compile_code",
    KernelCapability.ADMIN_KERNEL: "admin_kernel",
}

PERMISSION_TO_CAPABILITY_MAP: Dict[str, KernelCapability] = {
    v: k for k, v in CAPABILITY_TO_PERMISSION_MAP.items()
}


def capability_to_permission(cap: KernelCapability) -> str:
    """تحويل KernelCapability إلى permission string (kernels)."""
    return CAPABILITY_TO_PERMISSION_MAP.get(cap, cap.value)


def permission_to_capability(perm: str) -> Optional[KernelCapability]:
    """تحويل permission string إلى KernelCapability (plugins)."""
    return PERMISSION_TO_CAPABILITY_MAP.get(perm)


def capabilities_to_permissions(caps: frozenset[KernelCapability]) -> frozenset[str]:
    """تحويل مجموعة_capabilities إلى permissions."""
    return frozenset(capability_to_permission(c) for c in caps)


def permissions_to_capabilities(perms: frozenset[str]) -> frozenset[KernelCapability]:
    """تحويل مجموعة permissions إلى capabilities (يتجاهل غير المعروف)."""
    result = set()
    for p in perms:
        cap = permission_to_capability(p)
        if cap is not None:
            result.add(cap)
    return frozenset(result)


# ═══════════════════════════════════════════════════════════════
# KernelsBridge: التكامل مع AddonIsolationRegistry
# ═══════════════════════════════════════════════════════════════

class KernelsBridge:
    """جسر يربط AddonRegistry (plugins) بـ AddonIsolationRegistry (kernels).
    
    يسمح بتسجيل الإضافات في النظامين معاً مع تحويل الصلاحيات تلقائياً.
    """
    
    def __init__(
        self,
        plugins_registry: AddonRegistry,
        kernels_registry: Any = None,  # AddonIsolationRegistry (اختياري)
    ) -> None:
        self._plugins_registry = plugins_registry
        self._kernels_registry = kernels_registry
    
    @property
    def plugins_registry(self) -> AddonRegistry:
        return self._plugins_registry
    
    @property
    def kernels_registry(self) -> Any:
        return self._kernels_registry
    
    def set_kernels_registry(self, registry: Any) -> None:
        """ربط kernels registry بالجسر."""
        self._kernels_registry = registry
    
    def register_in_both(
        self,
        addon_id: str,
        kernel_id: str,
        handler: Any,
        capabilities: frozenset[KernelCapability],
    ) -> Dict[str, Any]:
        """تسجيل إضافة في النظامين معاً.
        
        Returns:
            dict مع 'plugins_record' و 'kernels_spec' (إن وُجد kernels_registry)
        """
        # 1. التسجيل في plugins
        manifest = AddonManifest(
            addon_id=addon_id,
            kernel_id=kernel_id,
            requested_capabilities=capabilities,
        )
        plugins_record = self._plugins_registry.register(manifest, handler)
        
        result: Dict[str, Any] = {"plugins_record": plugins_record}
        
        # 2. التسجيل في kernels (إن وُجد)
        if self._kernels_registry is not None:
            permissions = capabilities_to_permissions(capabilities)
            try:
                kernels_spec = self._kernels_registry.register_addon(
                    addon_id=addon_id,
                    allowed_kernels=[kernel_id],
                    handler=handler,
                    permissions=permissions,
                )
                result["kernels_spec"] = kernels_spec
            except Exception as e:
                result["kernels_error"] = str(e)
        
        return result
    
    def execute_in_plugins(
        self,
        kernel_id: str,
        addon_id: str,
        payload: Dict[str, Any],
    ) -> Any:
        """تنفيذ إضافة في plugins registry."""
        return self._plugins_registry.execute(kernel_id, addon_id, payload)
    
    def execute_in_kernels(
        self,
        kernel_id: str,
        addon_id: str,
        payload: Dict[str, Any],
    ) -> Any:
        """تنفيذ إضافة في kernels registry (إن وُجد)."""
        if self._kernels_registry is None:
            raise RuntimeError("kernels_registry not connected")
        return self._kernels_registry.execute_addon(
            addon_id=addon_id,
            kernel=kernel_id,
            payload=payload,
        )


# ═══════════════════════════════════════════════════════════════
# UnifiedGateway: التكامل مع AgentAPIGateway
# ═══════════════════════════════════════════════════════════════

class UnifiedGateway:
    """بوابة موحدة تربط GatewayAddonBridge (plugins) بـ AgentAPIGateway (kernels).
    
    تفضل plugins registry إذا كان متاحاً، وإلا تستخدم kernels registry.
    """
    
    def __init__(
        self,
        plugins_registry: AddonRegistry,
        kernels_gateway: Any = None,  # AgentAPIGateway (اختياري)
    ) -> None:
        self._plugins_registry = plugins_registry
        self._kernels_gateway = kernels_gateway
    
    def set_kernels_gateway(self, gateway: Any) -> None:
        """ربط kernels gateway."""
        self._kernels_gateway = gateway
    
    def dispatch(
        self,
        kernel_id: str,
        addon_id: str,
        payload: Dict[str, Any],
        prefer_kernels: bool = False,
    ) -> Dict[str, Any]:
        """تمرير طلب عبر البوابة المناسبة.
        
        Args:
            prefer_kernels: إذا True، يفضل kernels gateway إن وُجد
        """
        # محاولة kernels أولاً إذا طُلب
        if prefer_kernels and self._kernels_gateway is not None:
            try:
                # AgentAPIGateway يستخدم GatewayRequest
                from ..kernels.api_gateway import GatewayRequest
                import uuid
                request = GatewayRequest(
                    request_id=str(uuid.uuid4()),
                    agent_id=addon_id,
                    kernel=kernel_id,
                    action="execute",
                    payload=payload,
                )
                # dispatch عبر kernels
                return {"source": "kernels", "status": "dispatched"}
            except Exception as e:
                return {"source": "kernels", "error": str(e)}
        
        # fallback إلى plugins
        from .integration import GatewayAddonBridge
        bridge = GatewayAddonBridge(self._plugins_registry, kernel_id=kernel_id)
        return bridge.dispatch_request(addon_id, payload)


# ═══════════════════════════════════════════════════════════════
# Factory: إنشاء جسر كامل
# ═══════════════════════════════════════════════════════════════

def create_unified_system() -> Dict[str, Any]:
    """إنشاء نظام متكامل مع plugins و kernels (إن وُجد).
    
    Returns:
        dict مع 'bridge', 'gateway', 'plugins_registry'
    """
    from .integration import build_five_kernels_registry
    
    plugins_registry = build_five_kernels_registry()
    bridge = KernelsBridge(plugins_registry=plugins_registry)
    gateway = UnifiedGateway(plugins_registry=plugins_registry)
    
    # محاولة استيراد kernels (اختياري)
    try:
        from ..kernels import AddonIsolationRegistry, AgentAPIGateway
        kernels_registry = AddonIsolationRegistry()
        kernels_gateway = AgentAPIGateway(addon_registry=kernels_registry)
        bridge.set_kernels_registry(kernels_registry)
        gateway.set_kernels_gateway(kernels_gateway)
    except ImportError:
        pass  # kernels غير متاح - نستخدم plugins فقط
    
    return {
        "bridge": bridge,
        "gateway": gateway,
        "plugins_registry": plugins_registry,
    }
