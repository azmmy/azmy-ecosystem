from __future__ import annotations
try:
    from backbone_agents.llm.constants import DEFAULT_COMPILER_MODEL
except ModuleNotFoundError:
    from ..llm.constants import DEFAULT_COMPILER_MODEL
"""Unified compiler contract and shared helpers for Backbone Agents compilers."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, FrozenSet, List, Sequence

from ..ir.analyze import analyze as _analyze_contract
from ..ir.schema import IRGraph

DEFAULT_LLM_MODEL: str = DEFAULT_COMPILER_MODEL
DEFAULT_DEBATE_MAX_ROUNDS: int = 3

REGISTRY: Dict[str, Any] = {}


@dataclass(frozen=True)
class CompilerCapabilities:
    """Declarative metadata describing a compiler target and supported patterns."""

    name: str
    target_framework: str
    supported_patterns: FrozenSet[str] = field(default_factory=frozenset)
    produces_executable_code: bool = True


@dataclass
class CompileOutput:
    """Normalized compilation artifact container."""

    compiler_name: str
    output_dir: Path
    generated_files: List[Path] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def as_paths(self) -> List[Path]:
        return list(self.generated_files)


class CompilerPlugin(ABC):
    """Base plugin contract for target framework compilers."""

    name: str = "base"
    target_framework: str = "generic"
    supported_patterns: tuple[str, ...] | frozenset[str] | set[str] = ()

    @property
    def capabilities(self) -> CompilerCapabilities:
        patterns = frozenset(self.supported_patterns or ())
        return CompilerCapabilities(
            name=self.name,
            target_framework=self.target_framework,
            supported_patterns=patterns,
        )

    def supports_pattern(self, pattern: str) -> bool:
        """Return True if this compiler supports the requested pattern."""
        if not pattern:
            return False
        return pattern in set(self.supported_patterns or ())

    @abstractmethod
    def compile(self, contract: Any, output_dir: str | Path) -> Sequence[Path | str] | List[Path | str] | str:
        """Compile contract or IRGraph into generated artifact(s)."""
        raise NotImplementedError


BaseCompiler = CompilerPlugin


def register(plugin: Any) -> Any:
    """Register a compiler plugin instance in REGISTRY by its name."""
    name = getattr(plugin, "name", None)
    if not name or not isinstance(name, str):
        raise ValueError("Compiler plugin must define a non-empty string 'name'")
    REGISTRY[name] = plugin
    return plugin


def get(name: str) -> Any:
    """Retrieve a registered compiler plugin by name or raise KeyError."""
    if not REGISTRY:
        from . import _auto_register
        _auto_register()
    if name not in REGISTRY:
        raise KeyError(f"Unknown compiler plugin: {name!r}")
    return REGISTRY[name]


def is_ir(obj: Any) -> bool:
    """Return True if obj is already an IRGraph instance."""
    return isinstance(obj, IRGraph)


def to_ir(contract_or_ir: Any) -> IRGraph:
    """Convert a contract dict or pass through an existing IRGraph."""
    if isinstance(contract_or_ir, IRGraph):
        return contract_or_ir
    if not isinstance(contract_or_ir, dict):
        raise TypeError(f"Expected contract dict or IRGraph, got {type(contract_or_ir).__name__}")
    return _analyze_contract(contract_or_ir)


def ir_to_legacy_agents(ir: IRGraph) -> List[Dict[str, Any]]:
    """Convert IRGraph nodes and edges into legacy agent dictionaries."""
    outgoing: Dict[str, List[str]] = {}
    for edge in getattr(ir, "edges", ()) or ():
        outgoing.setdefault(edge.from_id, []).append(edge.to_id)

    agents: List[Dict[str, Any]] = []
    for node in getattr(ir, "nodes", ()) or ():
        extra_dict = dict(getattr(node, "extra", ()) or ())
        agent_dict: Dict[str, Any] = {
            "role_id": node.id,
            "identity": node.identity,
            "in_scope": list(node.in_scope or ()),
            "out_of_scope": list(node.out_of_scope or ()),
            "temperature": node.temperature,
            "tools": list(node.tools or ()),
            "next_agents": outgoing.get(node.id, []),
        }
        for k, v in extra_dict.items():
            agent_dict.setdefault(k, v)
        agents.append(agent_dict)
    return agents


def escape_py_string(value: Any) -> str:
    """Escape a string safely for embedding inside a single-quoted Python string literal."""
    text = "" if value is None else str(value)
    bs = chr(92)
    return (
        text.replace(bs, bs + bs)
        .replace("'", bs + "'")
        .replace("\r", bs + "r")
        .replace("\n", bs + "n")
    )


def write_generated(output_dir: str | Path, filename: str, content: str | Sequence[str]) -> Path:
    """Write generated source code (str or line sequence) to output_dir/filename."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    target_file = out_path / filename
    text = content if isinstance(content, str) else "".join(content)
    target_file.write_text(text, encoding="utf-8")
    return target_file


def compiler_supports_pattern(compiler: Any, pattern: str) -> bool:
    """Compatibility helper supporting both supports_pattern() and supported_patterns."""
    meth = getattr(compiler, "supports_pattern", None)
    if callable(meth):
        return bool(meth(pattern))
    supported = getattr(compiler, "supported_patterns", None)
    if supported is not None:
        return pattern in supported
    return False
