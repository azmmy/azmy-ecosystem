from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class GateSpec:
    gate_type: str  # "AND" | "OR" | "NOT" | "NAND" | "NOR" | "XOR" | "XNOR"
    inputs: tuple[int, ...]
    label: str = "gate_stage"
    max_fan_in: int = 8
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class LogicCheck:
    code: str
    severity: str
    message: str


@dataclass(frozen=True)
class LogicGatePackage:
    status: str
    decision: str
    gate_type: str
    output_bit: int
    truth_row: str
    checks: tuple[LogicCheck, ...] = field(default_factory=tuple)


class CircuitEvaluateLogicGatePattern:
    """Reusable CircuitSpec -> Evaluate -> LogicGate pattern for boolean logic gates."""

    SUPPORTED_GATES = ("AND", "OR", "NOT", "NAND", "NOR", "XOR", "XNOR")

    def normalize_gate_type(self, gate_type: str) -> str:
        norm = gate_type.strip().upper().replace("-", "_").replace(" ", "_")
        if norm not in self.SUPPORTED_GATES:
            raise ValueError(
                f"Unsupported gate_type '{gate_type}'. Expected one of {self.SUPPORTED_GATES}."
            )
        return norm

    def evaluate_gate(
        self, spec: GateSpec, gate_type: str
    ) -> tuple[int, str, list[LogicCheck]]:
        checks: list[LogicCheck] = []
        label = " ".join(spec.label.split()).strip() or "gate_stage"

        if spec.max_fan_in < 1:
            raise ValueError("max_fan_in must be at least 1")

        if not spec.inputs:
            raise ValueError("inputs cannot be empty")

        for bit in spec.inputs:
            if bit not in (0, 1):
                raise ValueError(f"Invalid logic signal '{bit}'. Expected binary 0 or 1.")

        if len(spec.inputs) > spec.max_fan_in:
            checks.append(
                LogicCheck(
                    code="FAN_IN_EXCEEDED",
                    severity="blocking",
                    message=(
                        f"Input count ({len(spec.inputs)}) exceeds max_fan_in ({spec.max_fan_in})."
                    ),
                )
            )

        if gate_type == "NOT":
            if len(spec.inputs) != 1:
                checks.append(
                    LogicCheck(
                        code="INVALID_NOT_ARITY",
                        severity="blocking",
                        message="NOT gate expects exactly 1 input bit.",
                    )
                )
            out = 0 if spec.inputs[0] == 1 else 1
        elif len(spec.inputs) < 2:
            checks.append(
                LogicCheck(
                    code="INSUFFICIENT_GATE_INPUTS",
                    severity="blocking",
                    message=f"{gate_type} gate requires at least 2 input bits.",
                )
            )
            out = 0
        else:
            if gate_type == "AND":
                out = 1 if all(b == 1 for b in spec.inputs) else 0
            elif gate_type == "OR":
                out = 1 if any(b == 1 for b in spec.inputs) else 0
            elif gate_type == "NAND":
                out = 0 if all(b == 1 for b in spec.inputs) else 1
            elif gate_type == "NOR":
                out = 0 if any(b == 1 for b in spec.inputs) else 1
            elif gate_type == "XOR":
                out = sum(spec.inputs) % 2
            elif gate_type == "XNOR":
                out = 1 if (sum(spec.inputs) % 2 == 0) else 0
            else:
                out = 0

        if len(spec.inputs) > 2 and gate_type in ("XOR", "XNOR"):
            checks.append(
                LogicCheck(
                    code="MULTI_INPUT_PARITY_SEMANTICS",
                    severity="warning",
                    message=(
                        f"{gate_type} with more than 2 inputs uses odd/even parity semantics."
                    ),
                )
            )

        inputs_str = "".join(str(b) for b in spec.inputs)
        truth_row = f"[{gate_type}] Stage={label} | Inputs={inputs_str} -> Out={out}"
        return out, truth_row, checks

    def gate(self, checks: list[LogicCheck]) -> tuple[str, str, list[LogicCheck]]:
        items = list(checks)
        if any(c.severity == "blocking" for c in items):
            return ("blocked", "HOLD_CIRCUIT", items)
        if items:
            return ("needs_review", "VERIFY_LOGIC", items)
        return ("ready", "APPROVE_GATE", items)


class LogicGatesDomainAgent:
    """Standalone specialist agent for boolean logic gate evaluation and verification."""

    name: str = "logic_gates_domain_agent"

    def __init__(
        self, pattern: CircuitEvaluateLogicGatePattern | None = None
    ) -> None:
        self.pattern = pattern or CircuitEvaluateLogicGatePattern()

    def run(self, spec: GateSpec) -> LogicGatePackage:
        gate_type = self.pattern.normalize_gate_type(spec.gate_type)
        out_bit, truth_row, raw_checks = self.pattern.evaluate_gate(spec, gate_type)
        status, decision, all_checks = self.pattern.gate(raw_checks)

        return LogicGatePackage(
            status=status,
            decision=decision,
            gate_type=gate_type,
            output_bit=out_bit,
            truth_row=truth_row,
            checks=tuple(all_checks),
        )
