"""
Ruby Heuristic Parser.
Extracts classes, modules, methods, and '#' comments from Ruby code.
Zero external dependencies. Strictly lazy-loaded. Uses built-in 're' module.
"""
from __future__ import annotations

import pathlib
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class DocInfo:
    """Represents parsed Ruby comment description."""
    description: str


@dataclass
class CodeEntity:
    """Represents a parsed Ruby class, module, or method."""
    type: str  # 'class', 'module', 'method'
    name: str
    line_number: int
    doc: DocInfo
    parameters: List[str] = field(default_factory=list)


def extract_doc(text: str, end_pos: int) -> DocInfo:
    """Extracts contiguous '#' comment lines immediately before end_pos."""
    preceding_text = text[:end_pos].rstrip()
    if not preceding_text:
        return DocInfo(description="")
    lines = preceding_text.split("\n")
    doc_lines: List[str] = []
    for line in reversed(lines):
        stripped = line.strip()
        if stripped.startswith("#"):
            doc_lines.insert(0, stripped[1:].strip())
        else:
            break
    return DocInfo(description=" ".join(doc_lines).strip())


def parse_ruby_code(source: str) -> List[CodeEntity]:
    """Parses Ruby source code and extracts semantic entities."""
    entities: List[CodeEntity] = []
    lines = source.split("\n")

    class_re = re.compile(r"^class\s+(?:self\s*<<\s*)?([A-Za-z_][A-Za-z0-9_:]*)")
    module_re = re.compile(r"^module\s+([A-Za-z_][A-Za-z0-9_:]*)")
    method_re = re.compile(r"^def\s+([A-Za-z_][A-Za-z0-9_?!*=.]*)(?:\(([^)]*)\)|(?:\s+([^#\n]+))?)?")

    for line_num, line in enumerate(lines, 1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        pos = len("\n".join(lines[: line_num - 1]))
        c_match = class_re.match(stripped)
        if c_match:
            entities.append(
                CodeEntity(
                    type="class",
                    name=c_match.group(1),
                    line_number=line_num,
                    doc=extract_doc(source,
                    pos),
                    parameters=[],
                )
            )
            continue

        mod_match = module_re.match(stripped)
        if mod_match:
            entities.append(
                CodeEntity(
                    type="module",
                    name=mod_match.group(1),
                    line_number=line_num,
                    doc=extract_doc(source,
                    pos),
                    parameters=[],
                )
            )
            continue

        m_match = method_re.match(stripped)
        if m_match:
            name = m_match.group(1)
            raw_params = m_match.group(2) if m_match.group(2) is not None else (m_match.group(3) or "")
            params: List[str] = []
            for p in raw_params.split(","):
                p = p.strip().lstrip("*&")
                if not p:
                    continue
                if ":" in p:
                    params.append(p.split(":", 1)[0].strip())
                else:
                    params.append(p.split("=", 1)[0].strip())
            entities.append(
                CodeEntity(
                    type="method",
                    name=name,
                    line_number=line_num,
                    doc=extract_doc(source,
                    pos),
                    parameters=params,
                )
            )

    return entities


def analyze_file(file_path: str) -> Dict[str, Any]:
    """Analyzes a Ruby file and returns extracted entities."""
    path = pathlib.Path(file_path)
    if not path.exists() or path.suffix not in [".rb", ".rake"]:
        return {"success": False, "error": "Invalid or non-Ruby file"}

    try:
        source = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        return {"success": False, "error": str(e)}

    entities = parse_ruby_code(source)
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
