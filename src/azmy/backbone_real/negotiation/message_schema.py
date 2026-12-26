"""مخطط رسائل التفاوض الآمن (Secure Negotiation Message Schema)"""
import time
import uuid
from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Dict, Any, Optional
import json

class MessageType(str, Enum):
    """أنواع رسائل التفاوض (Contract Net Protocol)"""
    CFP = "CFP"          # Call for Proposals - دعوة للعروض
    BID = "BID"          # عرض من مقاول
    ACCEPT = "ACCEPT"    # قبول العرض
    REJECT = "REJECT"    # رفض العرض
    INFORM = "INFORM"    # إعلام بنتيجة
    QUERY = "QUERY"      # استفسار

@dataclass
class NegotiationMessage:
    """رسالة تفاوض موقعة ومؤمنة"""
    message_type: str
    sender_id: str
    receiver_id: str
    task_id: str
    payload: Dict[str, Any] = field(default_factory=dict)
    message_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: float = field(default_factory=time.time)
    signature: Optional[str] = None
    ttl_seconds: int = 300  # صلاحية الرسالة 5 دقائق
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
    
    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'NegotiationMessage':
        required = {'message_type', 'sender_id', 'receiver_id', 'task_id'}
        if not required.issubset(data.keys()):
            raise ValueError(f"رسالة غير صالحة: الحقول الإلزامية مفقودة {required - data.keys()}")
        
        if data['message_type'] not in [t.value for t in MessageType]:
            raise ValueError(f"نوع رسالة غير معروف: {data['message_type']}")
        
        return cls(**data)
    
    def is_expired(self) -> bool:
        return (time.time() - self.timestamp) > self.ttl_seconds
    
    def get_signable_content(self) -> str:
        """المحتوى الذي يتم توقيعه (بدون التوقيع نفسه)"""
        content = {
            "message_type": self.message_type,
            "sender_id": self.sender_id,
            "receiver_id": self.receiver_id,
            "task_id": self.task_id,
            "message_id": self.message_id,
            "timestamp": self.timestamp,
            "payload": self.payload
        }
        return json.dumps(content, sort_keys=True, ensure_ascii=False)

@dataclass
class NegotiationResult:
    """نتيجة جلسة تفاوض"""
    task_id: str
    winner_id: Optional[str]
    status: str  # "awarded", "failed", "timeout"
    bids_received: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)
