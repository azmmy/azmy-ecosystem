"""
JavaScript/TypeScript Heuristic Parser.
Extracts functions, classes, and JSDoc comments from JS/TS code.
Zero external dependencies. Strictly lazy-loaded. Uses built-in 're' module.
"""
import re
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
import pathlib

@dataclass
class JSDocInfo:
    """Represents parsed JSDoc comment."""
    description: str
    params: List[str] = field(default_factory=list)
    returns: Optional[str] = None

@dataclass
class CodeEntity:
    """Represents a parsed function, method, or class."""
    # 'function', 'async_function', 'arrow_function', 'async_arrow_function', 'class', 'method', 'async_method'
    type: str
    name: str
    line_number: int
    jsdoc: JSDocInfo
    parameters: List[str] = field(default_factory=list)

def extract_jsdoc(text: str, end_pos: int) -> Optional[JSDocInfo]:
    """Extracts the nearest JSDoc comment before a given position."""
    jsdoc_pattern = r'/\*\*([\s\S]*?)\*/\s*$'
    preceding_text = text[:end_pos].rstrip()
    match = re.search(jsdoc_pattern, preceding_text)

    if not match:
        return None

    raw_jsdoc = match.group(1).strip()
    lines = raw_jsdoc.split('\n')

    description_lines = []
    params = []
    returns = None

    for line in lines:
        clean_line = re.sub(r'^\s*\*\s?', '', line).strip()
        if clean_line.startswith('@param'):
            params.append(clean_line)
        elif clean_line.startswith('@returns') or clean_line.startswith('@return'):
            returns = clean_line
        elif not clean_line.startswith('@'):
            description_lines.append(clean_line)

    return JSDocInfo(
        description=" ".join(description_lines).strip(),
        params=params,
        returns=returns
    )

def parse_jsts_code(source: str) -> List[CodeEntity]:
    """Parses JS/TS source code and extracts semantic entities."""
    entities = []
    lines = source.split('\n')

    # Patterns for JS/TS declarations (applied to stripped lines)
    patterns = [
        # Standard function: function name(params) or async function name(params)
        (r'^(?:export\s+)?(?:async\s+)?function\s+([a-zA-Z0-9_]+)\s*\(([^)]*)\)', 'function'),
        # Arrow function: const name = (params) => or const name = async (params) =>
        (r'^(?:export\s+)?(?:const|let|var)\s+([a-zA-Z0-9_]+)\s*=\s*(?:async\s+)?\(([^)]*)\)\s*=>', 'arrow_function'),
        # Class declaration: class Name
        (r'^(?:export\s+)?(?:abstract\s+)?class\s+([a-zA-Z0-9_]+)', 'class'),
        # Class method: async methodName(params) or methodName(params)
        # FIXED: Removed ^\s+ because the line is already stripped
        (r'^(?:async\s+)?([a-zA-Z0-9_]+)\s*\(([^)]*)\)(?:\s*:\s*[^{]+)?\s*\{', 'method')
    ]

    for line_num, line in enumerate(lines, 1):
        stripped = line.strip()
        if not stripped or stripped.startswith('//') or stripped.startswith('*'):
            continue

        for pattern, entity_type in patterns:
            match = re.match(pattern, stripped)
            if match:
                if entity_type == 'class':
                    name = match.group(1)
                    params = []
                else:
                    name = match.group(1)
                    params_str = match.group(2)
                    params = [p.strip().split(':')[0].split('=')[0].strip() for p in params_str.split(',') if p.strip()]

                # Robust async detection
                if 'async' in stripped:
                    if entity_type == 'function':
                        actual_type = 'async_function'
                    elif entity_type == 'arrow_function':
                        actual_type = 'async_arrow_function'
                    elif entity_type == 'method':
                        actual_type = 'async_method'
                    else:
                        actual_type = entity_type
                else:
                    actual_type = entity_type

                # Calculate position for JSDoc lookup
                pos_before_line = len('\n'.join(lines[:line_num-1]))
                jsdoc = extract_jsdoc(source, pos_before_line)

                entities.append(CodeEntity(
                    type=actual_type,
                    name=name,
                    line_number=line_num,
                    jsdoc=jsdoc or JSDocInfo(description=""),
                    parameters=params
                ))
                break # Move to next line after first match

    return entities

def analyze_file(file_path: str) -> Dict[str, Any]:
    """Analyzes a JS/TS file and returns extracted entities."""
    path = pathlib.Path(file_path)
    if not path.exists() or path.suffix not in ['.js', '.ts', '.jsx', '.tsx']:
        return {"success": False, "error": "Invalid or non-JS/TS file"}

    try:
        source = path.read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError) as e:
        return {"success": False, "error": str(e)}

    entities = parse_jsts_code(source)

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
                "jsdoc": {
                    "description": e.jsdoc.description,
                    "params": e.jsdoc.params,
                    "returns": e.jsdoc.returns
                }
            } for e in entities
        ]
    }
