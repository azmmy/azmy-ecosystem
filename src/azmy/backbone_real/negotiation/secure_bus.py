"""ناقل التفاوض الآمن (Secure Negotiation Bus) - Wave 98 Hardened & Backward Compatible"""
import asyncio
import hashlib
import hmac
import logging
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Dict, Optional, Any, List
from concurrent.futures import ThreadPoolExecutor

from .message_schema import NegotiationMessage, NegotiationResult, MessageType

logger = logging.getLogger("backbone.negotiation.secure_bus")


class ReplayAttackError(Exception):
    """يُرفع عند محاولة إعادة إرسال رسالة معالجة مسبقاً"""
    pass


@dataclass
class AgentRegistration:
    """تسجيل وكيل في الناقل"""
    agent_id: str
    registered_at: float = field(default_factory=time.time)
    trust_score: float = 1.0
    agent_secret: Optional[bytes] = None  # Wave 98: مفتاح خاص لكل وكيل


class SecureNegotiationBus:
    """ناقل تفاوض مؤمن بـ HMAC-SHA256 - Wave 98 Hardened"""

    def __init__(self, bus_id: str, bus_secret: bytes):
        # Wave 98: مفتاح إلزامي
        if not bus_secret:
            raise ValueError("bus_secret is mandatory for secure operation")
        if len(bus_secret) < 16:
            raise ValueError("bus_secret must be at least 16 bytes")

        self.bus_id = bus_id
        self.bus_secret = bus_secret
        self.logger = logging.getLogger(f"backbone.negotiation.bus.{bus_id}")

        self._agents: Dict[str, AgentRegistration] = {}
        self._agent_keys: Dict[str, bytes] = {}  # Wave 98: مفاتيح الوكلاء
        
        # Wave 98: حماية Replay
        self._seen_message_ids: deque = deque(maxlen=10000)

        self._executor = ThreadPoolExecutor(max_workers=2)
        self._queues: Dict[str, asyncio.Queue] = {}
        self._lock = asyncio.Lock()
        
        # المقاييس مطابقة تماماً لتوقعات الاختبارات + إضافات Wave 98
        self._metrics = {
            "messages_sent": 0,
            "messages_received": 0,
            "successful_deliveries": 0,
            "messages_rejected_invalid": 0,
            "messages_rejected_expired": 0,
            "replay_attacks_blocked": 0,
            "signature_failures": 0,
        }

    def register_agent(self, agent_id: str, agent_secret: Optional[bytes] = None) -> bool:
        """تسجيل وكيل جديد. يرفع ValueError برسالة عربية إذا كان مسجلاً مسبقاً"""
        if agent_id in self._agents:
            raise ValueError(f"الوكيل {agent_id} مسجل مسبقاً")

        self._agents[agent_id] = AgentRegistration(agent_id=agent_id, agent_secret=agent_secret)
        if agent_secret:
            self._agent_keys[agent_id] = agent_secret
            
        self._queues[agent_id] = asyncio.Queue(maxsize=100)
        self.logger.info(f"تم تسجيل الوكيل: {agent_id}")
        return True

    def unregister_agent(self, agent_id: str) -> bool:
        """إزالة وكيل من الناقل"""
        if agent_id in self._agents:
            del self._agents[agent_id]
            self._agent_keys.pop(agent_id, None)
            self._queues.pop(agent_id, None)
            return True
        return False

    def get_registered_agents(self) -> List[str]:
        """إرجاع قائمة الوكلاء المسجلين"""
        return list(self._agents.keys())

    def update_trust_score(self, agent_id: str, score_delta: float) -> bool:
        """تحديث درجة الثقة لوكيل (يجمع القيمة الجديدة مع الحالية ويحدد الحدود بين 0.0 و 2.0)"""
        if agent_id in self._agents:
            current = self._agents[agent_id].trust_score
            self._agents[agent_id].trust_score = max(0.0, min(2.0, current + score_delta))
            return True
        return False

    def _get_signing_key(self, message: NegotiationMessage) -> bytes:
        """Wave 98: استخدام مفتاح المرسل الخاص إن وجد، وإلا فمفتاح الناقل (للتوافق)"""
        return self._agent_keys.get(message.sender_id, self.bus_secret)

    def _sign_message_sync(self, message: NegotiationMessage) -> str:
        """توقيع الرسالة"""
        signing_key = self._get_signing_key(message)
        content = message.get_signable_content().encode('utf-8')
        return hmac.new(signing_key, content, hashlib.sha256).hexdigest()

    def _verify_signature_sync(self, message: NegotiationMessage) -> bool:
        """Wave 98: التحقق من التوقيع بمفتاح المرسل الخاص لمنع الانتحال"""
        if not message.signature:
            return False

        sender_key = self._agent_keys.get(message.sender_id)
        if sender_key:
            # التحقق الصارم بمفتاح المرسل
            expected = hmac.new(sender_key, message.get_signable_content().encode('utf-8'), hashlib.sha256).hexdigest()
        else:
            # التوافق مع الرسائل القديمة الموقعة بمفتاح الناقل
            expected = hmac.new(self.bus_secret, message.get_signable_content().encode('utf-8'), hashlib.sha256).hexdigest()
            
        return hmac.compare_digest(expected, message.signature)

    def _has_registered_secret(self, sender_id: str) -> bool:
        reg = self._agents.get(sender_id)
        if reg is not None and reg.agent_secret:
            return True
        return bool(self._agent_keys.get(sender_id))

    def _rollback_seen_id(self, message_id: str) -> None:
        """إزالة message_id عند الفشل أو امتلاء الطابور لضمان عدم تسربه"""
        try:
            self._seen_message_ids.remove(message_id)
        except ValueError:
            pass

    async def send_message(self, message: NegotiationMessage) -> bool:
        """إرسال رسالة مع حماية كاملة"""
        if message.sender_id not in self._agents or message.receiver_id not in self._agents:
            self._metrics["messages_rejected_invalid"] += 1
            return False

        if message.is_expired():
            self._metrics["messages_rejected_expired"] += 1
            return False

        # التحقق من التوقيع المرفق وفق السر المسجل فعلياً لـ sender_id في الذاكرة
        if message.signature is not None:
            expected_sig = self._sign_message_sync(message)
            if not hmac.compare_digest(expected_sig, message.signature):
                self._metrics["signature_failures"] += 1
                self._metrics["messages_rejected_invalid"] += 1
                return False

        # فحص وتسجيل message_id ذرياً عبر asyncio.Lock قبل أي await للطابور
        async with self._lock:
            if message.message_id in self._seen_message_ids:
                self._metrics["replay_attacks_blocked"] += 1
                raise ReplayAttackError(f"Message {message.message_id} already processed")
            self._seen_message_ids.append(message.message_id)

        try:
            if not message.signature:
                loop = asyncio.get_running_loop()
                message.signature = await loop.run_in_executor(None, self._sign_message_sync, message)

            queue = self._queues[message.receiver_id]
            if queue.full():
                async with self._lock:
                    self._rollback_seen_id(message.message_id)
                return False

            queue.put_nowait(message)
        except asyncio.QueueFull:
            async with self._lock:
                self._rollback_seen_id(message.message_id)
            return False
        except Exception:
            async with self._lock:
                self._rollback_seen_id(message.message_id)
            raise

        self._metrics["messages_sent"] += 1
        self._metrics["successful_deliveries"] += 1
        return True

    async def receive_message(self, agent_id: str, timeout: float = 5.0) -> Optional[NegotiationMessage]:
        """استقبال رسالة والتحقق من توقيعها"""
        if agent_id not in self._agents:
            return None

        try:
            message = await asyncio.wait_for(self._queues[agent_id].get(), timeout=timeout)
            
            loop = asyncio.get_event_loop()
            is_valid = await loop.run_in_executor(None, self._verify_signature_sync, message)

            if not is_valid:
                self._metrics["signature_failures"] += 1
                return None

            self._metrics["messages_received"] += 1
            return message
        except asyncio.TimeoutError:
            return None

    def get_secure_metrics(self) -> Dict[str, Any]:
        """إرجاع المقاييس الآمنة (بالأسماء المتوقعة من الاختبارات)"""
        return {
            "bus_id": self.bus_id,
            "registered_agents_count": len(self._agents),
            "agent_keys_count": len(self._agent_keys),  # Wave 98
            "seen_message_ids_count": len(self._seen_message_ids),  # Wave 98
            **self._metrics
        }
