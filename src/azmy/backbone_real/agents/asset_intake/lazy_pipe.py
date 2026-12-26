"""تشغيل كسول عند الطلب + أنبوب استدعاء معزول لوكيل الإضافات/الأصول."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Optional, Set

from .agent import DigitalAssetIntakeAgent
from .bus import Envelope, SecureNegotiationBus


DEFAULT_ALLOWED_ACTIONS: Set[str] = {
    DigitalAssetIntakeAgent.ACTION_SAVE,
    DigitalAssetIntakeAgent.ACTION_TAG,
    DigitalAssetIntakeAgent.ACTION_QUERY,
    DigitalAssetIntakeAgent.ACTION_DELETE,
}


@dataclass
class AddonSpec:
    """مواصفات وكيل إضافة معزول يعمل عند الطلب فقط."""

    pipe_id: str
    workspace: Path
    secret: bytes
    allowed_actions: Set[str] = field(default_factory=lambda: set(DEFAULT_ALLOWED_ACTIONS))
    agent_id: str = "addon_asset_intake"

    def __post_init__(self) -> None:
        if not self.pipe_id or not self.pipe_id.strip():
            raise ValueError("invalid_pipe_id")
        self.workspace = Path(self.workspace)
        if not isinstance(self.secret, (bytes, bytearray)) or len(self.secret) < SecureNegotiationBus.MIN_SECRET:
            raise ValueError("invalid_secret")
        self.secret = bytes(self.secret)
        self.allowed_actions = set(self.allowed_actions)


class DedicatedAddonPipe:
    """أنبوب استدعاء مخصص لوكيل إضافة خامل حتى أول استدعاء فعلي."""

    def __init__(self, spec: AddonSpec):
        self.spec = spec
        self._agent: Optional[DigitalAssetIntakeAgent] = None
        self._bus: Optional[SecureNegotiationBus] = None
        self._invocations: int = 0
        self._hooks: list[Callable[[str, dict[str, Any]], None]] = []

    @property
    def is_active(self) -> bool:
        """هل تم تهيئة الوكيل الفعلي؟ True فقط بعد أول طلب."""
        return self._agent is not None

    @property
    def invocations(self) -> int:
        return self._invocations

    def on_activate(self, hook: Callable[[str, dict[str, Any]], None]) -> None:
        self._hooks.append(hook)

    def _ensure_agent(self) -> DigitalAssetIntakeAgent:
        if self._agent is None:
            self._bus = SecureNegotiationBus(self.spec.secret)
            self._agent = DigitalAssetIntakeAgent(
                workspace=self.spec.workspace,
                secret=self.spec.secret,
                bus=self._bus,
            )
            for h in self._hooks:
                h(self.spec.pipe_id, {"agent_id": self.spec.agent_id, "workspace": str(self.spec.workspace)})
        return self._agent

    def _execute_envelope(self, env: Envelope) -> dict[str, Any]:
        if env.action not in self.spec.allowed_actions:
            return {
                "ok": False,
                "error": f"action_not_allowed:{env.action}",
                "pipe_id": self.spec.pipe_id,
                "reply_to": env.id,
            }
        agent = self._ensure_agent()
        self._invocations += 1
        res = agent.bus.dispatch(env)
        res.setdefault("pipe_id", self.spec.pipe_id)
        return res

    def send(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        """إنشاء رسالة موقعة وإرسالها عبر الأنبوب المخصص (يفعّل الوكيل عند الطلب)."""
        if action not in self.spec.allowed_actions:
            return {"ok": False, "error": f"action_not_allowed:{action}", "pipe_id": self.spec.pipe_id}
        self._ensure_agent()
        assert self._bus is not None
        env = self._bus.create(action, dict(payload))
        return self._execute_envelope(env)

    def dispatch_envelope(self, env: Envelope) -> dict[str, Any]:
        """تمرير Envelope موقع مسبقاً عبر الأنبوب المخصص."""
        return self._execute_envelope(env)


def build_lazy_asset_pipe(
    *,
    pipe_id: str,
    workspace: Path,
    secret: bytes,
    allowed_actions: Optional[Set[str]] = None,
    agent_id: str = "addon_asset_intake",
) -> DedicatedAddonPipe:
    """مصنع يبني أنبوباً معزولاً لوكيل الأصول دون تشغيله قبل الحاجة."""
    spec = AddonSpec(
        pipe_id=pipe_id,
        workspace=workspace,
        secret=secret,
        allowed_actions=allowed_actions if allowed_actions is not None else set(DEFAULT_ALLOWED_ACTIONS),
        agent_id=agent_id,
    )
    return DedicatedAddonPipe(spec)


async def dispatch_negotiation_message(
    pipe: DedicatedAddonPipe,
    bus: Any,
    message: Any,
) -> dict[str, Any]:
    """استقبال NegotiationMessage عبر SecureNegotiationBus الأساسي وتمريرها للأنبوب الكسول بعد التحقق."""
    try:
        from backbone_agents.negotiation.message_schema import MessageType
    except ModuleNotFoundError:
        from azmy.backbone_real.negotiation.message_schema import MessageType

    if hasattr(message, "is_expired") and message.is_expired():
        return {"ok": False, "error": "message_expired", "reply_to": message.message_id, "pipe_id": pipe.spec.pipe_id}

    verifier = getattr(bus, "_verify_signature_sync", None)
    if not callable(verifier) or not verifier(message):
        return {"ok": False, "error": "invalid_signature", "reply_to": message.message_id, "pipe_id": pipe.spec.pipe_id}

    payload = dict(message.payload or {})
    action = payload.get("action")
    if not action:
        if message.message_type == MessageType.QUERY.value:
            action = DigitalAssetIntakeAgent.ACTION_QUERY
        elif message.message_type == MessageType.INFORM.value:
            action = DigitalAssetIntakeAgent.ACTION_SAVE
        else:
            return {
                "ok": False,
                "error": f"unsupported_message_type:{message.message_type}",
                "reply_to": message.message_id,
                "pipe_id": pipe.spec.pipe_id,
            }

    res = pipe.send(action, payload)
    res["reply_to"] = message.message_id
    res["sender_id"] = message.sender_id
    return res


class AddonPipeRegistry:
    """سجل خفيف لأنابيب الإضافات المعزولة — يحتفظ بالمواصفات ولا يفعّل أي وكيل إلا عند الاستدعاء."""

    def __init__(self) -> None:
        self._pipes: dict[str, DedicatedAddonPipe] = {}

    def register(self, pipe: DedicatedAddonPipe, *, overwrite: bool = False) -> DedicatedAddonPipe:
        pid = pipe.spec.pipe_id
        if pid in self._pipes and not overwrite:
            raise ValueError(f"pipe_already_registered:{pid}")
        self._pipes[pid] = pipe
        return pipe

    def get(self, pipe_id: str) -> Optional[DedicatedAddonPipe]:
        return self._pipes.get(pipe_id)

    def send(self, pipe_id: str, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        pipe = self._pipes.get(pipe_id)
        if pipe is None:
            return {"ok": False, "error": f"unknown_pipe:{pipe_id}", "pipe_id": pipe_id}
        return pipe.send(action, payload)

    def status(self) -> dict[str, dict[str, Any]]:
        return {
            pid: {
                "active": p.is_active,
                "invocations": p.invocations,
                "agent_id": p.spec.agent_id,
                "allowed_actions": sorted(p.spec.allowed_actions),
            }
            for pid, p in self._pipes.items()
        }


def register_lazy_pipe_with_registries(
    pipe: DedicatedAddonPipe,
    *,
    addon_registry: Optional[AddonPipeRegistry] = None,
    orchestration_registry: Any = None,
    autonomous_registry: Any = None,
    overwrite: bool = False,
) -> dict[str, Any]:
    """ربط أنبوب كسول معزول بسجلات النظام دون تفعيل الوكيل أو فتح مساحة العمل."""
    registered_pipe = pipe
    if addon_registry is not None:
        registered_pipe = addon_registry.register(pipe, overwrite=overwrite)

    spec = registered_pipe.spec
    capabilities = sorted(spec.allowed_actions)
    meta = {
        "pipe_id": spec.pipe_id,
        "agent_id": spec.agent_id,
        "lazy": True,
        "active": registered_pipe.is_active,
        "allowed_actions": capabilities,
    }

    if orchestration_registry is not None:
        orchestration_registry.register(
            agent_id=spec.agent_id,
            capabilities=capabilities,
            metadata=dict(meta),
        )

        def _on_orch_activate(_pid: str, _info: dict[str, Any]) -> None:
            try:
                orchestration_registry.update_status(spec.agent_id, "idle", load=0.0)
                profile = getattr(orchestration_registry, "_agents", {}).get(spec.agent_id)
                if profile is not None and isinstance(profile.metadata, dict):
                    profile.metadata["active"] = True
            except Exception:
                pass

        registered_pipe.on_activate(_on_orch_activate)

    auto_id: Optional[str] = None
    if autonomous_registry is not None:
        auto_id = autonomous_registry.register(
            agent_name=spec.agent_id,
            agent_code=f"# lazy addon pipe binding for {spec.pipe_id}",
            metadata=dict(meta),
        )

    return {
        "pipe_id": spec.pipe_id,
        "agent_id": spec.agent_id,
        "autonomous_id": auto_id,
        "active": registered_pipe.is_active,
    }
