"""Manifest — sha256 checksums of contracts.json files in a tree."""
from __future__ import annotations
import hashlib
from pathlib import Path


CONTRACT_FILENAME = "contracts.json"


class Manifest:
    """Maps relative path -> sha256 hex digest for every contracts.json."""

    def __init__(self, entries=None):
        self.entries = dict(entries or {})

    @classmethod
    def build(cls, root):
        root = Path(root)
        entries = {}
        if not root.exists():
            return cls(entries)
        for path in root.rglob(CONTRACT_FILENAME):
            if not path.is_file():
                continue
            rel = path.relative_to(root).as_posix()
            entries[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
        return cls(entries)

    def as_dict(self):
        return dict(self.entries)

    def __contains__(self, key):
        return key in self.entries

    def __getitem__(self, key):
        return self.entries[key]

    def __eq__(self, other):
        if not isinstance(other, Manifest):
            return NotImplemented
        return self.entries == other.entries

    def __repr__(self):
        return "Manifest(" + str(len(self.entries)) + " entries)"
