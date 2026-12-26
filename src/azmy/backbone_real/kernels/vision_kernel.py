"""Lazy-loaded, isolated VisionKernel routing media tasks through AgentPipeManager."""
from __future__ import annotations

from typing import Any, Dict

def _audit():
    import sys
    pkg = sys.modules.get("backbone_agents.kernels")
    inst = getattr(pkg, "audit_kernel", None) if pkg is not None else None
    if inst is not None and hasattr(inst, "record"):
        return inst
    from .audit_kernel import AuditKernel
    return AuditKernel(auto_start=True)

from .base import BaseKernel, IsolationError
from .pipes import pipe_manager


class VisionKernel(BaseKernel):
    """Strictly isolated kernel for multimodal media tasks via pipes."""

    name: str = "vision"
    allowed_addons = frozenset({"image_analyzer_addon"})

    def process_media(self, media_ref: str, modality: str = "image", task: str = "describe") -> Dict[str, Any]:
        mod_key = modality.lower().strip()
        try:
            inv = pipe_manager.invoke(
                source_kernel=self.name,
                addon_name="image_analyzer_addon",
                payload={"media_ref": media_ref, "modality": mod_key, "task": task},
            )
            self._loaded = True
        except IsolationError as exc:
            _audit().record("vision_kernel", "isolation_blocked", "denied", str(exc))
            raise

        _audit().record("vision_kernel", "process_media", "ok", f"modality={mod_key}, ref={media_ref}")
        return {
            "kernel": self.name,
            "modality": mod_key,
            "media_ref": media_ref,
            "task": task,
            "agent": inv.agent_name,
            "invocation_id": inv.invocation_id,
            "language": "ar",
            "summary": f"معالجة {mod_key} للمصدر ({media_ref}) وفق المهمة: {task}",
        }

    def status(self) -> Dict[str, Any]:
        return {
            "kernel": self.name,
            "loaded": self._loaded,
            "allowed_addons": sorted(self._allowed_addons),
            "submodules": list(self._submodules.keys()),
        }
