from __future__ import annotations
from dataclasses import dataclass
@dataclass(frozen=True)
class MatMulOp:
    a_shape: tuple[int, ...]
    b_shape: tuple[int, ...]
    c_shape: tuple[int, ...]
    dtype: str = "float32"
    def flops(self) -> int: return 2 * self.a_shape[-2] * self.b_shape[-1] * self.a_shape[-1]
    def memory_bytes(self) -> int:
        sz = 4 if self.dtype == "float32" else 2
        a_sz = 1
        [a_sz := a_sz * d for d in self.a_shape]
        b_sz = 1
        [b_sz := b_sz * d for d in self.b_shape]
        c_sz = 1
        [c_sz := c_sz * d for d in self.c_shape]
        return (a_sz + b_sz + c_sz) * sz
@dataclass(frozen=True)
class ConvOp:
    input_shape: tuple[int, ...]
    kernel_shape: tuple[int, ...]
    stride: tuple[int, int] = (1, 1)
    padding: tuple[int, int] = (0, 0)
    dtype: str = "float32"
    def flops(self) -> int:
        N, C_in, H, W = self.input_shape
        C_out, _, kH, kW = self.kernel_shape
        sH, sW = self.stride
        pH, pW = self.padding
        H_out = (H + 2 * pH - kH) // sH + 1
        W_out = (W + 2 * pW - kW) // sW + 1
        return 2 * N * C_out * H_out * W_out * C_in * kH * kW
@dataclass(frozen=True)
class ElementWiseOp:
    op_type: str
    input_shapes: tuple[tuple[int, ...], ...]
    output_shape: tuple[int, ...]
    dtype: str = "float32"
    def flops(self) -> int:
        res = 1
        for d in self.output_shape:
            res *= d
        return res
