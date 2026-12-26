"""مدير العنقود (Cluster Manager)"""
import asyncio
import logging
from typing import Dict, List, Optional
from .node_registry import NodeRegistry, NodeInfo
from .secure_channel import SecureChannel

class ClusterManager:
    """مدير العنقود الموزع"""
    
    def __init__(self, cluster_secret: bytes):
        self.logger = logging.getLogger("backbone.distributed.cluster")
        self.registry = NodeRegistry()
        self.channel = SecureChannel(cluster_secret)
        self._active_tasks: Dict[str, str] = {}  # task_id -> node_id
    
    async def discover_nodes(self, broadcast_address: str = "255.255.255.255", port: int = 5000):
        """اكتشاف العقد عبر البث (Broadcast)"""
        self.logger.info(f"بدء اكتشاف العقد على {broadcast_address}:{port}")
        # في الإنتاج، سيتم استخدام UDP broadcast
        return True
    
    async def assign_task(self, task_id: str, task_data: Dict) -> Optional[str]:
        """توزيع مهمة على عقدة نشطة"""
        active_nodes = self.registry.get_active_nodes()
        if not active_nodes:
            self.logger.warning("لا توجد عقد نشطة لتوزيع المهمة")
            return None
        
        # اختيار العقدة ذات أعلى ثقة
        best_node = max(active_nodes, key=lambda n: n.trust_score)
        self._active_tasks[task_id] = best_node.node_id
        self.logger.info(f"تم توزيع المهمة {task_id} على العقدة {best_node.node_id}")
        return best_node.node_id
    
    async def get_task_status(self, task_id: str) -> Optional[str]:
        """الحصول على حالة المهمة"""
        return self._active_tasks.get(task_id)
    
    async def remove_task(self, task_id: str):
        """إزالة مهمة من القائمة"""
        if task_id in self._active_tasks:
            del self._active_tasks[task_id]
