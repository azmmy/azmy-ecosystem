"""
Go Heuristic Parser.
Extracts functions, methods, structs, and comments from Go code.
Zero external dependencies. Strictly lazy-loaded. Uses built-in 're' module.
"""
import re
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
import pathlib

@dataclass
class GoDocInfo:
    """Represents parsed Go comment."""
    description: str

@dataclass
class GoEntity:
    """Represents a parsed Go function, method, or struct."""
    type: str  # 'function', 'method', 'struct'
    name: str
    line_number: int
    doc: GoDocInfo
    parameters: List[str] = field(default_factory=list)
    receiver: Optional[str] = None

def extract_godoc(text: str, end_pos: int) -> GoDocInfo:
    """Extracts the nearest Go comment (// or /* */) before a given position."""
    preceding_text = text[:end_pos].rstrip()
    lines = preceding_text.split('\n')
    
    doc_lines = []
    # Read backwards to collect contiguous comment lines
    for line in reversed(lines):
        stripped = line.strip()
        if stripped.startswith('//'):
            doc_lines.insert(0, stripped[2:].strip())
        elif stripped == '*/':
            # Simple block comment end, skip for now or handle minimally
            pass
        elif stripped.startswith('/*'):
            doc_lines.insert(0, stripped[2:].strip())
            break
        elif not stripped:
            # Empty line breaks the comment block
            break
        else:
            break
            
    return GoDocInfo(description=" ".join(doc_lines).strip())

def parse_go_code(source: str) -> List[GoEntity]:
    """Parses Go source code and extracts semantic entities."""
    entities = []
    lines = source.split('\n')

    # Patterns for Go declarations (applied to stripped lines)
    patterns = [
        # Struct: type Name struct {
        (r'^type\s+([a-zA-Z0-9_]+)\s+struct\s*\{', 'struct'),
        # Function/Method: func (receiver) Name(params) or func Name(params)
        (r'^func\s+(?:\(([^)]+)\)\s+)?([a-zA-Z0-9_]+)\s*\(([^)]*)\)', 'func_or_method')
    ]

    for line_num, line in enumerate(lines, 1):
        stripped = line.strip()
        if not stripped or stripped.startswith('//') or stripped.startswith('/*') or stripped.startswith('*'):
            continue

        for pattern, entity_type in patterns:
            match = re.match(pattern, stripped)
            if match:
                if entity_type == 'struct':
                    name = match.group(1)
                    params = []
                    receiver = None
                    actual_type = 'struct'
                else:
                    receiver_str = match.group(1)
                    name = match.group(2)
                    params_str = match.group(3)
                    
                    receiver = receiver_str.strip() if receiver_str else None
                    actual_type = 'method' if receiver else 'function'
                    
                    # Extract parameter names (simplified)
                    params = []
                    for p in params_str.split(','):
                        p = p.strip()
                        if p:
                            # Handle "name type" or just "name"
                            parts = p.split()
                            if parts:
                                # Take the first part as name (might be name or type if unnamed, but we try name)
                                # A better heuristic: if 2 parts, first is name. If 1 part, it's the name (or type).
                                params.append(parts[0])

                pos_before_line = len('\n'.join(lines[:line_num-1]))
                doc = extract_godoc(source, pos_before_line)

                entities.append(GoEntity(
                    type=actual_type,
                    name=name,
                    line_number=line_num,
                    doc=doc,
                    parameters=params,
                    receiver=receiver
                ))
                break # Move to next line after first match

    return entities

def analyze_file(file_path: str) -> Dict[str, Any]:
    """Analyzes a Go file and returns extracted entities."""
    path = pathlib.Path(file_path)
    if not path.exists() or path.suffix != '.go':
        return {"success": False, "error": "Invalid or non-Go file"}

    try:
        source = path.read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError) as e:
        return {"success": False, "error": str(e)}

    entities = parse_go_code(source)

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
                "receiver": e.receiver,
                "doc": e.doc.description
            } for e in entities
        ]
    }
