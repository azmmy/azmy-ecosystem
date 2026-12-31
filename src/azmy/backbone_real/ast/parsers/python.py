"""
Python Heuristic Parser.
Extracts functions, async functions, classes, and docstrings/comments from Python code.
Zero external dependencies. Strictly lazy-loaded. Uses built-in 're' and 'ast' modules.
"""
from __future__ import annotations

import ast
import pathlib
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class DocInfo:
    """Represents parsed Python docstring or comment description."""
    description: str


@dataclass
class CodeEntity:
    """Represents a parsed Python class, function, or async function."""
    type: str  # 'class', 'function', 'async_function'
    name: str
    line_number: int
    doc: DocInfo
    parameters: List[str] = field(default_factory=list)


def _extract_leading_comments(lines: List[str], line_number: int) -> str:
    """Extracts contiguous '#' comment lines immediately above line_number (1-based)."""
    if line_number <= 1:
        return ""
    comment_lines: List[str] = []
    for idx in range(line_number - 2, -1, -1):
        stripped = lines[idx].strip()
        if stripped.startswith("#"):
            comment_lines.insert(0, stripped[1:].strip())
        else:
            break
    return " ".join(comment_lines).strip()


def parse_python_code(source: str) -> List[CodeEntity]:
    """Parses Python source code and extracts semantic entities."""
    entities: List[CodeEntity] = []
    lines = source.split("\n")

    try:
        tree = ast.parse(source)
    except SyntaxError:
        pattern = re.compile(r"^\s*(async\s+def|def|class)\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*(?:\(([^)]*)\))?")
        for line_num, line in enumerate(lines, 1):
            match = pattern.match(line)
            if not match:
                continue
            kw, name, raw_params = match.groups()
            if kw == "class":
                etype = "class"
                params: List[str] = []
            elif kw.startswith("async"):
                etype = "async_function"
                params = [p.split(":")[0].split("=")[0].strip() for p in (raw_params or "").split(",") if p.strip()]
            else:
                etype = "function"
                params = [p.split(":")[0].split("=")[0].strip() for p in (raw_params or "").split(",") if p.strip()]
            desc = _extract_leading_comments(lines, line_num)
            entities.append(
            CodeEntity(
                type=etype,
                name=name,
                line_number=line_num,
                doc=DocInfo(description=desc),
                parameters=params,
            )
        )
        return entities

    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            doc_str = ast.get_docstring(node, clean=True) or _extract_leading_comments(lines, node.lineno)
            entities.append(
                CodeEntity(
                    type="class",
                    name=node.name,
                    line_number=node.lineno,
                    doc=DocInfo(description=doc_str),
                    parameters=[],
                )
            )
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            etype = "async_function" if isinstance(node, ast.AsyncFunctionDef) else "function"
            doc_str = ast.get_docstring(node, clean=True) or _extract_leading_comments(lines, node.lineno)
            args_list = [a.arg for a in node.args.posonlyargs] + [a.arg for a in node.args.args]
            if node.args.vararg:
                args_list.append(f"*{node.args.vararg.arg}")
            args_list.extend(a.arg for a in node.args.kwonlyargs)
            if node.args.kwarg:
                args_list.append(f"**{node.args.kwarg.arg}")
            entities.append(
                CodeEntity(
                    type=etype,
                    name=node.name,
                    line_number=node.lineno,
                    doc=DocInfo(description=doc_str),
                    parameters=args_list,
                )
            )

    entities.sort(key=lambda e: e.line_number)
    return entities


def analyze_file(file_path: str) -> Dict[str, Any]:
    """Analyzes a Python file and returns extracted entities."""
    path = pathlib.Path(file_path)
    if not path.exists() or path.suffix not in [".py", ".pyi"]:
        return {"success": False, "error": "Invalid or non-Python file"}

    try:
        source = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        return {"success": False, "error": str(e)}

    entities = parse_python_code(source)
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
