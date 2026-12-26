"""Local Append-Only Ledger — v8.6 (Tactical Audit).

Each decision is appended to a local ledger, then Merkle root is signed with Ed25519.
The ledger is append-only (no modification allowed).
"""
from __future__ import annotations
import json
import time
from pathlib import Path
from .merkle import MerkleTree


class AuditLedger:
    """Append-only ledger with Merkle tree."""

    def __init__(self, session_id: str, base_dir: Path | None = None):
        self.session_id = session_id
        self.base_dir = base_dir or Path.home() / ".backbone" / "audit"
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.ledger_path = self.base_dir / f"{session_id}.jsonl"
        self.merkle = MerkleTree()
        self._load_existing()

    def _load_existing(self):
        """Load existing leaves from ledger."""
        if not self.ledger_path.is_file():
            return
        for line in self.ledger_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                record = json.loads(line)
                self.merkle.add_leaf(record["decision"])
            except (json.JSONDecodeError, KeyError):
                continue

    def append(self, decision: dict) -> str:
        """Append a decision to ledger (returns leaf hash)."""
        record = {
            "timestamp": time.time(),
            "session_id": self.session_id,
            "decision": decision,
        }
        leaf = self.merkle.add_leaf(record["decision"])
        record["leaf"] = leaf
        with self.ledger_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        return leaf

    def root(self) -> str:
        """Compute Merkle root."""
        return self.merkle.compute_root()

    def verify(self) -> tuple[bool, str]:
        """Verify ledger integrity (recompute Merkle root)."""
        if not self.ledger_path.is_file():
            return False, "ledger غير موجود"
        merkle = MerkleTree()
        for line in self.ledger_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                return False, "سطر غير صالح في ledger"
            leaf = merkle.add_leaf(record["decision"])
            if leaf != record.get("leaf"):
                return False, f"leaf متلاعب به: {leaf}"
        return True, f"Merkle root: {merkle.compute_root()}"

    def stats(self) -> dict:
        return {
            "session_id": self.session_id,
            "leaves": len(self.merkle.leaves),
            "root": self.root(),
            "ledger_path": str(self.ledger_path),
        }
