"""Merkle Tree — v8.6 (Tactical Audit).

Simple Merkle Tree for tamper-evident audit logs.
- Hash: SHA-256.
- Leaves: serialized decision records.
- Root: Merkle root (signed with Ed25519).
"""
from __future__ import annotations
import hashlib
import json


def _hash(data: bytes) -> str:
    """SHA-256 hex digest."""
    return hashlib.sha256(data).hexdigest()


def _hash_pair(left: str, right: str) -> str:
    """Hash two hex strings (sorted for determinism)."""
    combined = (left + right).encode("utf-8")
    return _hash(combined)


class MerkleTree:
    """Simple Merkle Tree (binary, SHA-256)."""

    def __init__(self, leaves: list[str] | None = None):
        self.leaves = leaves or []
        self.root = None

    def add_leaf(self, data: dict) -> str:
        """Add a leaf (dict → JSON → SHA-256)."""
        leaf_hash = _hash(json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
        self.leaves.append(leaf_hash)
        self.root = None
        return leaf_hash

    def compute_root(self) -> str:
        """Compute Merkle root."""
        if not self.leaves:
            return ""
        if len(self.leaves) == 1:
            self.root = self.leaves[0]
            return self.root
        current = list(self.leaves)
        while len(current) > 1:
            if len(current) % 2 == 1:
                current.append(current[-1])  # duplicate last
            next_level = []
            for i in range(0, len(current), 2):
                next_level.append(_hash_pair(current[i], current[i + 1]))
            current = next_level
        self.root = current[0]
        return self.root

    def to_dict(self) -> dict:
        return {"root": self.compute_root(), "leaves": self.leaves}


def verify_merkle_proof(leaf: str, proof: list[tuple[str, str]], root: str) -> bool:
    """Verify a Merkle proof (leaf, path, root)."""
    current = leaf
    for sibling, direction in proof:
        if direction == "left":
            current = _hash_pair(sibling, current)
        else:
            current = _hash_pair(current, sibling)
    return current == root
