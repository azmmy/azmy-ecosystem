"""
Rust Heuristic Parser.
Extracts functions, methods, structs, and doc comments from Rust code.
Zero external dependencies. Strictly lazy-loaded. Uses built-in 're' module.
"""
import re
from dataclasses import dataclass, field
from typing import List, Dict, Any
import pathlib

@dataclass
class RustDocInfo:
    """Represents parsed Rust doc comment."""
    description: str

@dataclass
class RustEntity:
    """Represents a parsed Rust function, method, or struct."""
    type: str  # 'function', 'method', 'struct'
    name: str
    line_number: int
    doc: RustDocInfo
    parameters: List[str] = field(default_factory=list)

def extract_rustdoc(text: str, end_pos: int) -> RustDocInfo:
    """Extracts the nearest Rust doc comment (/// or //!) before a given position."""
    preceding_text = text[:end_pos].rstrip()
    lines = preceding_text.split('\n')
    
    doc_lines = []
    for line in reversed(lines):
        stripped = line.strip()
        if stripped.startswith('///'):
            doc_lines.insert(0, stripped[3:].strip())
        elif stripped.startswith('//!'):
            doc_lines.insert(0, stripped[3:].strip())
        elif not stripped:
            # Empty line breaks the doc comment block
            break
        else:
            break
            
    return RustDocInfo(description=" ".join(doc_lines).strip())

def parse_rust_code(source: str) -> List[RustEntity]:
    """Parses Rust source code and extracts semantic entities."""
    entities = []
    lines = source.split('\n')

    # Patterns for Rust declarations (applied to stripped lines)
    patterns = [
        # Struct: pub struct Name { or struct Name {
        (r'^(?:pub\s+)?(?:unsafe\s+)?struct\s+([a-zA-Z0-9_]+)', 'struct'),
        # Function/Method: pub async fn name(params) or fn name(params)
        (r'^(?:pub\s+)?(?:async\s+)?fn\s+([a-zA-Z0-9_]+)\s*\(([^)]*)\)', 'func_or_method')
    ]

    for line_num, line in enumerate(lines, 1):
        stripped = line.strip()
        if not stripped or stripped.startswith('//') or stripped.startswith('/*'):
            continue

        for pattern, entity_type in patterns:
            match = re.match(pattern, stripped)
            if match:
                if entity_type == 'struct':
                    name = match.group(1)
                    params = []
                    actual_type = 'struct'
                else:
                    name = match.group(1)
                    params_str = match.group(2)
                    
                    # Extract parameter names (simplified heuristic)
                    params = []
                    for p in params_str.split(','):
                        p = p.strip()
                        if p:
                            parts = p.split(':')
                            if len(parts) >= 2:
                                # First part is name (might have 'mut ')
                                param_name = parts[0].replace('mut', '').strip()
                                if param_name:
                                    params.append(param_name)
                            else:
                                # Might be 'self', '&self', or '&mut self'
                                if 'self' in p:
                                    params.append('self')
                    
                    # Check if it's a method (has self as first param)
                    if params and 'self' in params[0]:
                        actual_type = 'method'
                    else:
                        actual_type = 'function'

                pos_before_line = len('\n'.join(lines[:line_num-1]))
                doc = extract_rustdoc(source, pos_before_line)

                entities.append(RustEntity(
                    type=actual_type,
                    name=name,
                    line_number=line_num,
                    doc=doc,
                    parameters=params
                ))
                break # Move to next line after first match

    return entities

def analyze_file(file_path: str) -> Dict[str, Any]:
    """Analyzes a Rust file and returns extracted entities."""
    path = pathlib.Path(file_path)
    if not path.exists() or path.suffix != '.rs':
        return {"success": False, "error": "Invalid or non-Rust file"}

    try:
        source = path.read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError) as e:
        return {"success": False, "error": str(e)}

    entities = parse_rust_code(source)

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
