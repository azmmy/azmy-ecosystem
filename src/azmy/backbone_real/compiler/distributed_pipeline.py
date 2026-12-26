from dataclasses import dataclass, field
from typing import List, Dict

@dataclass(frozen=True)
class ComputeNode:
    node_id: str
    workload_size: int

@dataclass(frozen=True)
class DistributedShard:
    device_id: int
    assigned_nodes: List[ComputeNode] = field(default_factory=list)

class DistributedPipelineOrchestrator:
    """
    منسق التدفق الموزع (Distributed Pipeline Orchestrator) المسؤول 
    عن تقطيع الرسوم البيانية للحوسبة وتوزيعها على وحدات متعددة (Multi-Device).
    """
    def __init__(self, nodes: List[ComputeNode], total_devices: int):
        self.nodes = nodes
        self.total_devices = total_devices

    def partition_graph(self) -> List[DistributedShard]:
        shards = [DistributedShard(device_id=i) for i in range(self.total_devices)]
        
        # توزيع Nodes بالتساوي على الأجهزة المتاحة (Round-Robin Partitioning)
        for index, node in enumerate(self.nodes):
            target_device = index % self.total_devices
            shards[target_device].assigned_nodes.append(node)
            
        return shards

if __name__ == "__main__":
    # محاكاة عقد حوسبة متعددة لمهام الوكلاء
    nodes = [
        ComputeNode(node_id=f"Agent_Task_{i}", workload_size=512) 
        for i in range(6)
    ]
    
    orchestrator = DistributedPipelineOrchestrator(nodes, total_devices=2)
    shards = orchestrator.partition_graph()
    
    for shard in shards:
        print(f"[Device GPU:{shard.device_id}] Assigned Tasks: {[n.node_id for n in shard.assigned_nodes]}")
