"""
Tree-of-Thought (ToT) Reasoning Engine
محرك استدلال شجري يتيح استكشاف مسارات تفكير متعددة، تقييمها، وتقليم المسارات الضعيفة.
Zero external dependencies. Strictly lazy-loaded.
"""
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
import hashlib
import json

@dataclass
class ThoughtNode:
    node_id: str
    content: str
    reasoning: str
    score: float
    parent_id: Optional[str] = None
    children_ids: List[str] = field(default_factory=list)
    is_terminal: bool = False
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "node_id": self.node_id, "content": self.content, "reasoning": self.reasoning,
            "score": self.score, "parent_id": self.parent_id, "children_ids": self.children_ids,
            "is_terminal": self.is_terminal, "timestamp": self.timestamp.isoformat(), "metadata": self.metadata
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ThoughtNode':
        return cls(
            node_id=data["node_id"], content=data["content"], reasoning=data["reasoning"],
            score=data["score"], parent_id=data.get("parent_id"), children_ids=data.get("children_ids", []),
            is_terminal=data.get("is_terminal", False), timestamp=datetime.fromisoformat(data["timestamp"]),
            metadata=data.get("metadata", {})
        )

@dataclass
class TreeOfThought:
    tree_id: str
    problem: str
    root_id: str
    nodes: Dict[str, ThoughtNode] = field(default_factory=dict)
    best_path_ids: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def add_node(self, node: ThoughtNode) -> None:
        self.nodes[node.node_id] = node
        if node.parent_id and node.parent_id in self.nodes:
            self.nodes[node.parent_id].children_ids.append(node.node_id)

    def update_score(self, node_id: str, new_score: float) -> None:
        if node_id in self.nodes:
            self.nodes[node_id].score = max(0.0, min(1.0, new_score))

    def set_best_path(self, path_ids: List[str]) -> None:
        self.best_path_ids = path_ids
        self.completed_at = datetime.now()

    def get_path_contents(self) -> List[str]:
        return [self.nodes[nid].content for nid in self.best_path_ids if nid in self.nodes]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tree_id": self.tree_id, "problem": self.problem, "root_id": self.root_id,
            "nodes": {nid: n.to_dict() for nid, n in self.nodes.items()},
            "best_path_ids": self.best_path_ids, "created_at": self.created_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None, "metadata": self.metadata
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'TreeOfThought':
        tree = cls(
            tree_id=data["tree_id"], problem=data["problem"], root_id=data["root_id"],
            best_path_ids=data.get("best_path_ids", []),
            created_at=datetime.fromisoformat(data["created_at"]),
            completed_at=datetime.fromisoformat(data["completed_at"]) if data.get("completed_at") else None,
            metadata=data.get("metadata", {})
        )
        tree.nodes = {nid: ThoughtNode.from_dict(n) for nid, n in data["nodes"].items()}
        return tree

class TreeOfThoughtEngine:
    def __init__(self):
        self.trees: Dict[str, TreeOfThought] = {}

    def generate_tree_id(self, problem: str) -> str:
        return hashlib.sha256(f"tot:{problem}:{datetime.now().isoformat()}".encode()).hexdigest()[:16]

    def generate_node_id(self, tree_id: str, content: str) -> str:
        return hashlib.md5(f"{tree_id}:{content}".encode()).hexdigest()[:12]

    def create_tree(self, problem: str, root_content: str, root_reasoning: str, metadata: Optional[Dict[str, Any]] = None) -> TreeOfThought:
        tree_id = self.generate_tree_id(problem)
        # تصحيح: توليد معرف الجذر أولاً لتمريره إلى TreeOfThought
        root_node_id = self.generate_node_id(tree_id, root_content)
        
        tree = TreeOfThought(tree_id=tree_id, problem=problem, root_id=root_node_id, metadata=metadata or {})
        
        root_node = ThoughtNode(
            node_id=root_node_id,
            content=root_content, reasoning=root_reasoning, score=1.0, parent_id=None
        )
        tree.add_node(root_node)
        self.trees[tree_id] = tree
        return tree

    def expand_node(self, tree_id: str, parent_node_id: str, expansions: List[Dict[str, Any]]) -> List[str]:
        if tree_id not in self.trees:
            raise ValueError(f"Tree {tree_id} not found")
        tree = self.trees[tree_id]
        if parent_node_id not in tree.nodes:
            raise ValueError(f"Node {parent_node_id} not found")
        
        child_ids = []
        for exp in expansions:
            node = ThoughtNode(
                node_id=self.generate_node_id(tree_id, exp["content"]),
                content=exp["content"], reasoning=exp.get("reasoning", ""),
                score=exp.get("score", 0.5), parent_id=parent_node_id,
                is_terminal=exp.get("is_terminal", False), metadata=exp.get("metadata", {})
            )
            tree.add_node(node)
            child_ids.append(node.node_id)
        return child_ids

    def evaluate_and_prune(self, tree_id: str, threshold: float = 0.3) -> int:
        if tree_id not in self.trees:
            raise ValueError(f"Tree {tree_id} not found")
        tree = self.trees[tree_id]
        
        to_remove = [nid for nid, node in tree.nodes.items() if node.score < threshold and nid != tree.root_id]
        for nid in to_remove:
            parent_id = tree.nodes[nid].parent_id
            if parent_id and parent_id in tree.nodes:
                if nid in tree.nodes[parent_id].children_ids:
                    tree.nodes[parent_id].children_ids.remove(nid)
            del tree.nodes[nid]
        return len(to_remove)

    def find_best_path(self, tree_id: str) -> List[str]:
        if tree_id not in self.trees:
            raise ValueError(f"Tree {tree_id} not found")
        tree = self.trees[tree_id]
        
        paths = []
        queue = [[tree.root_id]]
        
        while queue:
            current_path = queue.pop(0)
            current_node_id = current_path[-1]
            current_node = tree.nodes[current_node_id]
            
            if current_node.is_terminal or not current_node.children_ids:
                paths.append(current_path)
            else:
                for child_id in current_node.children_ids:
                    queue.append(current_path + [child_id])
        
        if not paths:
            return [tree.root_id]
            
        best_path = max(paths, key=lambda p: sum(tree.nodes[nid].score for nid in p) / len(p))
        tree.set_best_path(best_path)
        return best_path

    def get_statistics(self, tree_id: str) -> Dict[str, Any]:
        if tree_id not in self.trees:
            raise ValueError(f"Tree {tree_id} not found")
        tree = self.trees[tree_id]
        terminal_nodes = sum(1 for n in tree.nodes.values() if n.is_terminal)
        return {
            "total_nodes": len(tree.nodes),
            "terminal_nodes": terminal_nodes,
            "best_path_length": len(tree.best_path_ids),
            "is_completed": tree.completed_at is not None
        }
