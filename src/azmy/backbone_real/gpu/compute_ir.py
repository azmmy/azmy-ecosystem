from __future__ import annotations
from dataclasses import dataclass
from typing import Any
from .types import TensorType, ScalarType
@dataclass(frozen=True)
class ComputeNode:
    id: str
    op_type: str
    inputs: tuple[str, ...] = ()
    output_type: TensorType | ScalarType | None = None
    attributes: tuple[tuple[str, Any], ...] = ()
    def to_dict(self) -> dict:
        d = {"id": self.id, "op_type": self.op_type, "inputs": list(self.inputs), "attributes": dict(self.attributes)}
        if self.output_type:
            d["output_type"] = self.output_type.to_dict()
        return d
@dataclass(frozen=True)
class ComputeEdge:
    from_id: str
    to_id: str
    data_type: TensorType | ScalarType | None = None
    def to_dict(self) -> dict:
        d = {"from_id": self.from_id, "to_id": self.to_id}
        if self.data_type:
            d["data_type"] = self.data_type.to_dict()
        return d
@dataclass(frozen=True)
class ComputeGraph:
    name: str
    nodes: tuple[ComputeNode, ...] = ()
    edges: tuple[ComputeEdge, ...] = ()
    metadata: tuple[tuple[str, Any], ...] = ()
    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "nodes": [n.to_dict() for n in self.nodes],
            "edges": [e.to_dict() for e in self.edges],
            "metadata": dict(self.metadata),
        }
    def total_flops(self) -> int: return 0
    def total_memory_bytes(self) -> int:
        return sum(
            n.output_type.size_bytes()
            for n in self.nodes
            if n.output_type and isinstance(n.output_type, TensorType)
        )
