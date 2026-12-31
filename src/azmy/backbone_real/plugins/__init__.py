from .capabilities import CapabilityVerifier, CapabilityViolationError, KernelCapability, KernelPermissionPolicy
from .integration import (
    CompilerAddonHookRunner, GatewayAddonBridge, RuntimeAddonRunner, TelemetryAddonCollector,
    build_five_kernels_registry, create_default_addon_registry,
    FIVE_KERNEL_IDS, FIVE_KERNEL_POLICIES, FIVE_KERNEL_INITIAL_STATES,
)
from .isolation import AddonExecutionContext, IsolatedAddonRunner
from .kernels_bridge import (
    KernelsBridge, UnifiedGateway, create_unified_system,
    capability_to_permission, capabilities_to_permissions, permission_to_capability, permissions_to_capabilities,
)
from .registry import AddonHandler, AddonManifest, AddonRegistry, RegisteredAddon
from .task_dispatcher import KernelTaskDispatcher, Task, TaskResult, TaskType, TASK_TO_KERNEL_MAP
from .test_dispatcher import (
    KERNEL_MARKERS,
    DistributedTestReport,
    KernelTestResult,
    run_distributed_tests,
    run_kernel_tests,
)

__all__ = [
    "AddonExecutionContext", "AddonHandler", "AddonManifest", "AddonRegistry",
    "CapabilityVerifier", "CapabilityViolationError", "CompilerAddonHookRunner",
    "DistributedTestReport", "GatewayAddonBridge", "IsolatedAddonRunner", "KERNEL_MARKERS",
    "KernelCapability", "KernelPermissionPolicy", "KernelTaskDispatcher", "KernelTestResult",
    "KernelsBridge", "RegisteredAddon", "RuntimeAddonRunner", "TASK_TO_KERNEL_MAP",
    "Task", "TaskResult", "TaskType", "TelemetryAddonCollector", "UnifiedGateway",
    "build_five_kernels_registry", "capability_to_permission", "capabilities_to_permissions",
    "create_default_addon_registry", "create_unified_system",
    "FIVE_KERNEL_IDS", "FIVE_KERNEL_POLICIES", "FIVE_KERNEL_INITIAL_STATES",
    "permission_to_capability", "permissions_to_capabilities", "run_distributed_tests", "run_kernel_tests",
]
