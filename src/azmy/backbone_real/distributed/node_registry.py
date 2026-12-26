"""سجل العقد الآمن (Secure Node Registry) - باستخدام المكتبة القياسية فقط"""
import uuid
import time
import logging
import hashlib
from dataclasses import dataclass, field
from typing import Dict, List, Optional

@dataclass
class NodeInfo:
    node_id: str
    public_key_hash: str  # بصمة المفتاح العام (SHA-256)
    address: str
    port: int
    last_seen: float
    trust_score: float = 1.0

class NodeRegistry:
    """سجل آمن للعقد في العنقود الموزع"""
    
    def __init__(self):
        self.logger = logging.getLogger("backbone.distributed.registry")
        self._nodes: Dict[str, NodeInfo] = {}
        self._local_node_id = str(uuid.uuid4())
        # في الإنتاج، سيتم تحميل المفتاح من ملف آمن
        self._local_public_key_hash = hashlib.sha256(
            f"backbone_node_{self._local_node_id}".encode()
        ).hexdigest()
    
    def get_local_node_id(self) -> str:
        return self._local_node_id
    
    def get_local_public_key_hash(self) -> str:
        return self._local_public_key_hash
    
    def register_node(self, node_id: str, public_key_hash: str, address: str, port: int) -> bool:
        """تسجيل عقدة جديدة في السجل"""
        if node_id == self._local_node_id:
            self.logger.warning(f"رفض تسجيل العقدة المحلية: {node_id}")
            return False
        if not public_key_hash or len(public_key_hash) != 64:
            self.logger.error(f"بصمة مفتاح غير صالحة من العقدة: {node_id}")
            return False
        
        self._nodes[node_id] = NodeInfo(
            node_id=node_id,
            public_key_hash=public_key_hash,
            address=address,
            port=port,
            last_seen=time.time()
        )
        self.logger.info(f"تم تسجيل العقدة: {node_id}")
        return True
    
    def get_active_nodes(self, timeout_seconds: float = 60.0) -> List[NodeInfo]:
        """الحصول على العقد النشطة فقط"""
        current_time = time.time()
        return [
            node for node in self._nodes.values()
            if (current_time - node.last_seen) < timeout_seconds
        ]
    
    def update_node_heartbeat(self, node_id: str) -> bool:
        """تحديث وقت آخر رؤية للعقدة"""
        if node_id in self._nodes:
            self._nodes[node_id].last_seen = time.time()
            return True
        return False
    
    def remove_node(self, node_id: str) -> bool:
        """إزالة عقدة من السجل"""
        if node_id in self._nodes:
            del self._nodes[node_id]
            self.logger.info(f"تم إزالة العقدة: {node_id}")
            return True
        return False
