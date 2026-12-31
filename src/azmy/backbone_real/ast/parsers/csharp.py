"""
C# Heuristic Parser.
Extracts classes, interfaces, records, methods, and doc comments from C# code.
Zero external dependencies. Strictly lazy-loaded. Uses built-in 're' module.
"""
from __future__ import annotations

import pathlib
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class DocInfo:
    """Represents parsed C# doc comment."""
    description: str


@dataclass
class CodeEntity:
    """Represents a parsed C# class, interface, record, or method."""
    type: str  # 'class', 'interface', 'record', 'method'
    name: str
    line_number: int
    doc: DocInfo
    parameters: List[str] = field(default_factory=list)


def extract_doc(text: str, end_pos: int) -> DocInfo:
    """Extracts contiguous '///' or '//' comments immediately before end_pos."""
    preceding_text = text[:end_pos].rstrip()
    if not preceding_text:
        return DocInfo(description="")
    lines = preceding_text.split("\n")
    doc_lines: List[str] = []
    for line in reversed(lines):
        stripped = line.strip()
        if stripped.startswith("///"):
            cleaned = re.sub(r"<[^>]+>", "", stripped[3:]).strip()
            if cleaned:
                doc_lines.insert(0, cleaned)
        elif stripped.startswith("//"):
            doc_lines.insert(0, stripped[2:].strip())
        else:
            break
    return DocInfo(description=" ".join(doc_lines).strip())


def parse_csharp_code(source: str) -> List[CodeEntity]:
    """Parses C# source code and extracts semantic entities."""
    entities: List[CodeEntity] = []
    lines = source.split("\n")

    type_pattern = re.compile(
        r"^(?:public|internal|private|protected|\s)*(?:static|sealed|abstract|partial|\s)*"
        r"(class|interface|record)\s+([A-Za-z_][A-Za-z0-9_]*)"
    )
    method_pattern = re.compile(
        r"^(?:public|internal|private|protected|\s)*(?:static|virtual|override|async|sealed|extern|\s)*"
        r"[A-Za-z_][A-Za-z0-9_<>\[\],?\s]*\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(([^)]*)\)"
    )

    for line_num, line in enumerate(lines, 1):
        stripped = line.strip()
        if not stripped or stripped.startswith("//") or stripped.startswith("["):
            continue

        t_match = type_pattern.match(stripped)
        if t_match:
            etype, name = t_match.groups()
            pos = len("\n".join(lines[: line_num - 1]))
            entities.append(
                CodeEntity(
                    type=etype,
                    name=name,
                    line_number=line_num,
                    doc=extract_doc(source, pos),
                    parameters=[],
                )
            )
            continue

        if "=" in stripped.split("(")[0] and "=>" not in stripped:
            continue

        m_match = method_pattern.match(stripped)
        if m_match:
            name, raw_params = m_match.groups()
            if name in {"if", "for", "foreach", "while", "switch", "catch", "lock", "using", "return", "new"}:
                continue
            params: List[str] = []
            for p in raw_params.split(","):
                p = p.strip()
                if not p:
                    continue
                tokens = p.replace("?", "").split()
                if tokens:
                    params.append(tokens[-1])
            pos = len("\n".join(lines[: line_num - 1]))
            entities.append(
                CodeEntity(
                    type="method",
                    name=name,
                    line_number=line_num,
                    doc=extract_doc(source, pos),
                    parameters=params,
                )
            )

    return entities


def analyze_file(file_path: str) -> Dict[str, Any]:
    """Analyzes a C# file and returns extracted entities."""
    path = pathlib.Path(file_path)
    if not path.exists() or path.suffix != ".cs":
        return {"success": False, "error": "Invalid or non-C# file"}

    try:
        source = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        return {"success": False, "error": str(e)}

    entities = parse_csharp_code(source)
    return {
        "success": True,
        "file_path": str(path),
        "entity_count": len(entities),
        "entities": [
            {
                "type": e.type,
                "name": e.name,
                "line": e.line_number,
                "parameters": e.parameters,
                "doc": e.doc.description,
            }
            for e in entities
        ],
    }
