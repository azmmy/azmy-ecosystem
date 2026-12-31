from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class DigitalInputBrief:
    source_name: str
    raw_input: str
    encoding: str = "hex"  # "hex" | "binary" | "ascii"
    analysis_mode: str = "protocol_decode"  # "protocol_decode" | "pattern_scan" | "entropy_check"
    expected_min_bytes: int = 1
    max_bytes: int = 4096
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class RevEngCheck:
    code: str
    severity: str
    message: str


@dataclass(frozen=True)
class ReverseEngineeringPackage:
    status: str
    decision: str
    encoding: str
    analysis_mode: str
    byte_length: int
    entropy_bits_per_byte: float
    signature_hex: str
    findings_summary: str
    checks: tuple[RevEngCheck, ...] = field(default_factory=tuple)


class SignalDecodeRevEngGatePattern:
    """Reusable SignalCapture -> DecodeAnalyze -> RevEngGate pattern for digital inputs."""

    SUPPORTED_ENCODINGS = ("hex", "binary", "ascii")
    SUPPORTED_MODES = ("protocol_decode", "pattern_scan", "entropy_check")

    def normalize_encoding(self, encoding: str) -> str:
        norm = encoding.strip().lower().replace("-", "_").replace(" ", "_")
        if norm not in self.SUPPORTED_ENCODINGS:
            raise ValueError(
                f"Unsupported encoding '{encoding}'. Expected one of {self.SUPPORTED_ENCODINGS}."
            )
        return norm

    def normalize_mode(self, mode: str) -> str:
        norm = mode.strip().lower().replace("-", "_").replace(" ", "_")
        if norm not in self.SUPPORTED_MODES:
            raise ValueError(
                f"Unsupported analysis_mode '{mode}'. Expected one of {self.SUPPORTED_MODES}."
            )
        return norm

    def decode_input(self, raw_input: str, encoding: str) -> bytes:
        cleaned = "".join(raw_input.split()).strip()
        if not cleaned:
            raise ValueError("raw_input cannot be empty")

        if encoding == "hex":
            norm_hex = cleaned.removeprefix("0x").removeprefix("0X").replace(":", "").replace("_", "")
            if not norm_hex or len(norm_hex) % 2 != 0:
                raise ValueError("Invalid hex payload: must be non-empty even-length hex digits.")
            try:
                return bytes.fromhex(norm_hex)
            except ValueError as exc:
                raise ValueError("Invalid hexadecimal characters in raw_input.") from exc

        if encoding == "binary":
            bits = cleaned.replace("_", "")
            if not bits or any(ch not in ("0", "1") for ch in bits):
                raise ValueError("Invalid binary stream: expected only '0' and '1' digits.")
            pad_len = (-len(bits)) % 8
            padded = ("0" * pad_len) + bits
            return bytes(int(padded[i : i + 8], 2) for i in range(0, len(padded), 8))

        # encoding == "ascii"
        try:
            return raw_input.strip().encode("ascii")
        except UnicodeEncodeError as exc:
            raise ValueError("Invalid ASCII input: contains non-ASCII characters.") from exc

    @staticmethod
    def compute_entropy(data: bytes) -> float:
        if not data:
            return 0.0
        length = len(data)
        counts: dict[int, int] = {}
        for byte_val in data:
            counts[byte_val] = counts.get(byte_val, 0) + 1
        entropy = 0.0
        for count in counts.values():
            p = count / length
            entropy -= p * math.log2(p)
        return round(entropy, 4)

    def analyze(
        self, brief: DigitalInputBrief, payload: bytes, encoding: str, mode: str
    ) -> tuple[float, str, str, list[RevEngCheck]]:
        checks: list[RevEngCheck] = []
        source = " ".join(brief.source_name.split()).strip()
        byte_len = len(payload)
        entropy = self.compute_entropy(payload)
        sig_hex = payload[:4].hex().upper() if payload else "NONE"

        if brief.expected_min_bytes < 1 or brief.max_bytes < brief.expected_min_bytes:
            raise ValueError("Invalid byte bounds: expected_min_bytes >= 1 and max_bytes >= expected_min_bytes.")

        if byte_len < brief.expected_min_bytes:
            checks.append(
                RevEngCheck(
                    code="TRUNCATED_INPUT",
                    severity="blocking",
                    message=(
                        f"Payload size ({byte_len}B) is below expected_min_bytes ({brief.expected_min_bytes}B)."
                    ),
                )
            )
        elif byte_len > brief.max_bytes:
            checks.append(
                RevEngCheck(
                    code="OVERSIZED_INPUT",
                    severity="blocking",
                    message=(
                        f"Payload size ({byte_len}B) exceeds max_bytes ({brief.max_bytes}B)."
                    ),
                )
            )

        if entropy >= 7.8:
            checks.append(
                RevEngCheck(
                    code="HIGH_ENTROPY_PACKED_OR_ENCRYPTED",
                    severity="warning",
                    message=(
                    f"High Shannon entropy ({entropy:.4f} bits/B) "
                    "suggests compression, encryption, or random noise."
                ),
                )
            )
        elif entropy == 0.0 and byte_len >= 4:
            checks.append(
                RevEngCheck(
                    code="CONSTANT_BYTE_STREAM",
                    severity="warning",
                    message="Zero entropy across multi-byte stream indicates static/padded signal.",
                )
            )

        printable_count = sum(1 for b in payload if 32 <= b <= 126)
        printable_ratio = (printable_count / byte_len) if byte_len else 0.0
        summary = (
            f"[{mode.upper()}:{encoding.upper()}] Source={source} | Bytes={byte_len} | "
            f"Entropy={entropy:.4f}b/B | HeaderHex={sig_hex} | Printable={printable_ratio:.0%}"
        )
        return entropy, sig_hex, summary, checks

    def gate(self, checks: list[RevEngCheck]) -> tuple[str, str, list[RevEngCheck]]:
        items = list(checks)
        if any(c.severity == "blocking" for c in items):
            return ("blocked", "REJECT_CAPTURE", items)
        if items:
            return ("needs_review", "INSPECT_FURTHER", items)
        return ("ready", "APPROVE_ANALYSIS", items)


class ReverseEngineeringDomainAgent:
    """Standalone specialist agent for reverse-engineering digital inputs and signals."""

    name: str = "reverse_engineering_agent"

    def __init__(
        self, pattern: SignalDecodeRevEngGatePattern | None = None
    ) -> None:
        self.pattern = pattern or SignalDecodeRevEngGatePattern()

    def run(self, brief: DigitalInputBrief) -> ReverseEngineeringPackage:
        if not brief.source_name or not brief.source_name.strip():
            raise ValueError("source_name cannot be empty")

        enc = self.pattern.normalize_encoding(brief.encoding)
        mode = self.pattern.normalize_mode(brief.analysis_mode)
        payload = self.pattern.decode_input(brief.raw_input, enc)
        entropy, sig_hex, summary, raw_checks = self.pattern.analyze(
            brief, payload, enc, mode
        )
        status, decision, all_checks = self.pattern.gate(raw_checks)

        return ReverseEngineeringPackage(
            status=status,
            decision=decision,
            encoding=enc,
            analysis_mode=mode,
            byte_length=len(payload),
            entropy_bits_per_byte=entropy,
            signature_hex=sig_hex,
            findings_summary=summary,
            checks=tuple(all_checks),
        )
