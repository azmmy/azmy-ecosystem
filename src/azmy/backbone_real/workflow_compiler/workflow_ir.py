"""
Workflow Intermediate Representation (IR)
التمثيل الوسيط للتدفقات: يحدد العقد والعلاقات بينها بشكل هيكلي.
Zero external dependencies.
"""
from typing import List, Dict, Any
from dataclasses import dataclass, field


@dataclass
class WorkflowNode:
    node_id: str
    action: str
    config: Dict[str, Any] = field(default_factory=dict)
    depends_on: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "node_id": self.node_id,
            "action": self.action,
            "config": self.config,
            "depends_on": self.depends_on
        }


@dataclass
class WorkflowIR:
    name: str
    nodes: List[WorkflowNode] = field(default_factory=list)
    description: str = ""

    def add_node(self, node: WorkflowNode) -> None:
        self.nodes.append(node)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "nodes": [n.to_dict() for n in self.nodes]
        }
