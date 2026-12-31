"""
Java/Kotlin Heuristic Parser.
Extracts classes, interfaces, methods, and functions with doc comments from Java/Kotlin code.
Zero external dependencies. Strictly lazy-loaded. Uses built-in 're' module.
"""
import re
from dataclasses import dataclass, field
from typing import List, Dict, Any
import pathlib

@dataclass
class DocInfo:
    """Represents parsed documentation comment."""
    description: str

@dataclass
class CodeEntity:
    """Represents a parsed class, interface, method, or function."""
    type: str  # 'class', 'interface', 'method', 'function'
    name: str
    line_number: int
    doc: DocInfo
    parameters: List[str] = field(default_factory=list)

def extract_doc(text: str, end_pos: int) -> DocInfo:
    """Extracts the nearest doc comment (/** */ or ///) before a given position."""
    preceding_text = text[:end_pos].rstrip()
    lines = preceding_text.split('\n')

    doc_lines = []
    for line in reversed(lines):
        stripped = line.strip()
        if stripped.startswith('///'):
            doc_lines.insert(0, stripped[3:].strip())
        elif stripped.startswith('*'):
            doc_lines.insert(0, stripped[1:].strip())
        elif stripped.startswith('/**'):
            doc_lines.insert(0, stripped[3:].strip())
            break
        elif not stripped:
            break
        else:
            break

    return DocInfo(description=" ".join(doc_lines).strip())

def parse_java_kotlin_code(source: str) -> List[CodeEntity]:
    """Parses Java/Kotlin source code and extracts semantic entities."""
    entities = []
    lines = source.split('\n')

    # Patterns for Java/Kotlin declarations (applied to stripped lines)
    patterns = [
        # Class: public class Name or class Name
        (
        r'^(?:public\s+|private\s+|protected\s+|internal\s+)?'
        r'(?:abstract\s+|data\s+|sealed\s+)?class\s+([a-zA-Z0-9_]+)',
        'class',
    ),
        # Interface: public interface Name or interface Name
        (r'^(?:public\s+|private\s+|protected\s+|internal\s+)?interface\s+([a-zA-Z0-9_]+)', 'interface'),
        # Method/Function: public void name(params) or fun name(params)
        (
            r'^(?:public\s+|private\s+|protected\s+|internal\s+|'
            r'override\s+|suspend\s+)?(?:static\s+)?'
            r'(?:[a-zA-Z0-9_<>{}\[\],\s]+\s+)?'
            r'([a-zA-Z0-9_]+)\s*\(([^)]*)\)',
            'method_or_func',
        )
    ]

    for line_num, line in enumerate(lines, 1):
        stripped = line.strip()
        if not stripped or stripped.startswith('//') or stripped.startswith('*') or stripped.startswith('/*'):
            continue

        for pattern, entity_type in patterns:
            match = re.match(pattern, stripped)
            if match:
                if entity_type in ('class', 'interface'):
                    name = match.group(1)
                    params = []
                    actual_type = entity_type
                else:
                    name = match.group(1)
                    params_str = match.group(2)
                    # Simple parameter extraction
                    params = [
                        p.strip().split(':')[0].split(' ')[-1].strip()
                        for p in params_str.split(',')
                        if p.strip()
                    ]

                    # Distinguish between method (inside class) and top-level function (Kotlin)
                    # Heuristic: if it has a return type before the name in Java, or 'fun' in Kotlin
                    prefixes = ('public', 'private', 'protected', 'override', 'suspend')
                    if 'fun ' in stripped or (
                        ' ' in stripped.split(name)[0] and not stripped.startswith(prefixes)
                    ):
                        actual_type = 'function'
                    else:
                        actual_type = 'method'

                pos_before_line = len('\n'.join(lines[:line_num-1]))
                doc = extract_doc(source, pos_before_line)

                entities.append(CodeEntity(
                    type=actual_type,
                    name=name,
                    line_number=line_num,
                    doc=doc,
                    parameters=params
                ))
                break # Move to next line after first match

    return entities

def analyze_file(file_path: str) -> Dict[str, Any]:
    """Analyzes a Java/Kotlin file and returns extracted entities."""
    path = pathlib.Path(file_path)
    if not path.exists() or path.suffix not in ['.java', '.kt', '.kts']:
        return {"success": False, "error": "Invalid or non-Java/Kotlin file"}

    try:
        source = path.read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError) as e:
        return {"success": False, "error": str(e)}

    entities = parse_java_kotlin_code(source)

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
                "doc": e.doc.description
            } for e in entities
        ]
    }
