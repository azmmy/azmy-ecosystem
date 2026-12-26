from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Iterable, Set


class KernelCapability(str, Enum):
    READ_CONTEXT = "kernel:read_context"
    EMIT_EVENTS = "kernel:emit_events"
    INVOKE_TOOLS = "kernel:invoke_tools"
    ACCESS_GATEWAY = "kernel:access_gateway"
    ACCESS_FILESYSTEM = "kernel:access_filesystem"
    ACCESS_NETWORK = "kernel:access_network"
    COMPILE_CODE = "kernel:compile_code"
    ADMIN_KERNEL = "kernel:admin_kernel"


class CapabilityViolationError(PermissionError):
    def __init__(self, addon_id: str, kernel_id: str, capability: KernelCapability) -> None:
        self.addon_id = addon_id
        self.kernel_id = kernel_id
        self.capability = capability
        super().__init__(
            f"Addon '{addon_id}' lacks capability '{capability.value}' on kernel '{kernel_id}'"
        )


@dataclass(frozen=True)
class KernelPermissionPolicy:
    kernel_id: str
    allowed_capabilities: frozenset[KernelCapability] = field(default_factory=frozenset)
    max_addons: int = 32

    def allows(self, capability: KernelCapability) -> bool:
        return capability in self.allowed_capabilities


class CapabilityVerifier:
    def __init__(self, policies: dict[str, KernelPermissionPolicy] | None = None) -> None:
        self._policies: dict[str, KernelPermissionPolicy] = dict(policies or {})

    def register_policy(self, policy: KernelPermissionPolicy) -> None:
        self._policies[policy.kernel_id] = policy

    def get_policy(self, kernel_id: str) -> KernelPermissionPolicy:
        if kernel_id not in self._policies:
            raise KeyError(f"No permission policy registered for kernel '{kernel_id}'")
        return self._policies[kernel_id]

    def verify_grant(
        self,
        addon_id: str,
        kernel_id: str,
        requested: Iterable[KernelCapability],
    ) -> frozenset[KernelCapability]:
        policy = self.get_policy(kernel_id)
        granted: Set[KernelCapability] = set()
        for cap in requested:
            if not policy.allows(cap):
                raise CapabilityViolationError(addon_id, kernel_id, cap)
            granted.add(cap)
        return frozenset(granted)

    def assert_allowed(
        self,
        addon_id: str,
        kernel_id: str,
        granted: frozenset[KernelCapability],
        capability: KernelCapability,
    ) -> None:
        policy = self.get_policy(kernel_id)
        if capability not in granted or not policy.allows(capability):
            raise CapabilityViolationError(addon_id, kernel_id, capability)
