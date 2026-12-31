from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Tuple
@dataclass(frozen=True)
class TensorType:
    dtype: str
    shape: Tuple[int, ...]
    layout: str = "NCHW"
    def to_dict(self) -> dict: return {"dtype": self.dtype, "shape": list(self.shape), "layout": self.layout}
    def numel(self) -> int:
        res = 1
        for d in self.shape:
            res *= d
        return res
    def size_bytes(self) -> int:
        sizes = {"float32": 4, "float16": 2, "int32": 4, "int8": 1}
        return self.numel() * sizes.get(self.dtype, 4)
@dataclass(frozen=True)
class ScalarType:
    dtype: str
    value: Any = None
    def to_dict(self) -> dict: return {"dtype": self.dtype, "value": self.value}
@dataclass(frozen=True)
class MemoryType:
    space: str
    size_bytes: int = 0
    alignment: int = 16
    def to_dict(self) -> dict: return {"space": self.space, "size_bytes": self.size_bytes, "alignment": self.alignment}
