"""
C/C++ Heuristic Parser.
Extracts structs, classes, functions, and methods with doc comments from C/C++ code.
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
    """Represents a parsed struct, class, function, or method."""
    type: str  # 'struct', 'class', 'function', 'method'
    name: str
    line_number: int
    doc: DocInfo
    parameters: List[str] = field(default_factory=list)

def extract_doc(text: str, end_pos: int) -> DocInfo:
    """Extracts the nearest doc comment (// or /* */) before a given position."""
    preceding_text = text[:end_pos].rstrip()
    lines = preceding_text.split('\n')

    doc_lines = []
    for line in reversed(lines):
        stripped = line.strip()
        if stripped.startswith('//'):
            doc_lines.insert(0, stripped[2:].strip())
        elif stripped.startswith('*'):
            doc_lines.insert(0, stripped[1:].strip())
        elif stripped.startswith('/*'):
            doc_lines.insert(0, stripped[2:].strip())
            break
        elif not stripped:
            break
        else:
            break

    return DocInfo(description=" ".join(doc_lines).strip())

def parse_c_cpp_code(source: str) -> List[CodeEntity]:
    """Parses C/C++ source code and extracts semantic entities."""
    entities = []
    lines = source.split('\n')

    # Patterns for C/C++ declarations (applied to stripped lines)
    # Excludes control flow keywords to avoid false positives
    control_keywords = r'(?!(?:if|for|while|switch|catch|return|sizeof|alignof|decltype)\b)'

    patterns = [
        # Struct/Class: struct Name or class Name
        (r'^(?:typedef\s+)?(?:struct|class)\s+([a-zA-Z0-9_]+)', 'struct_or_class'),
        # Function/Method: return_type name(params)
        # Simplified heuristic: looks for word chars, spaces, pointers, then name, then (params)
        (
            rf'^{control_keywords}(?:static\s+|inline\s+|virtual\s+|'
            rf'constexpr\s+|extern\s+)?(?:[a-zA-Z0-9_*&<>[\],\s]+)\s+'
            rf'([a-zA-Z0-9_]+)\s*\(([^)]*)\)',
            'func_or_method',
        )
    ]

    for line_num, line in enumerate(lines, 1):
        stripped = line.strip()
        if not stripped or stripped.startswith('//') or stripped.startswith('/*') or stripped.startswith('*'):
            continue

        for pattern, entity_type in patterns:
            match = re.match(pattern, stripped)
            if match:
                if entity_type == 'struct_or_class':
                    name = match.group(1)
                    params = []
                    actual_type = 'class' if 'class' in stripped.lower() else 'struct'
                else:
                    name = match.group(1)
                    params_str = match.group(2)
                    # Simple parameter extraction (handles "type name" or just "name")
                    params = []
                    for p in params_str.split(','):
                        p = p.strip()
                        if p and p != 'void':
                            parts = p.split()
                            if len(parts) >= 2:
                                params.append(parts[-1].replace('*', '').replace('&', '').strip())
                            elif len(parts) == 1:
                                params.append(parts[0].replace('*', '').replace('&', '').strip())

                    # Heuristic to distinguish method (has 'this' context or inside class) vs function
                    # For static analysis, we assume top-level is function, indented or with class scope is method
                    # A simple heuristic: if it has a scope resolution operator :: it's a method
                    if '::' in stripped.split(name)[0] or (
                line.startswith(' ')
                and 'class' in ''.join(lines[max(0, line_num - 10):line_num]).lower()
            ):
                        actual_type = 'method'
                    else:
                        actual_type = 'function'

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
    """Analyzes a C/C++ file and returns extracted entities."""
    path = pathlib.Path(file_path)
    if not path.exists() or path.suffix not in ['.c', '.cpp', '.cc', '.cxx', '.h', '.hpp']:
        return {"success": False, "error": "Invalid or non-C/C++ file"}

    try:
        source = path.read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError) as e:
        return {"success": False, "error": str(e)}

    entities = parse_c_cpp_code(source)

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
