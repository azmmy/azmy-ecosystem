"""
Dependency Graph Analyzer Module.
Extracts import dependencies from Python source code using static AST analysis.
Zero external dependencies. Strictly lazy-loaded.
"""
import ast
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Dict, Any, Set

@dataclass
class DependencyNode:
    """Represents a module and its imports."""
    module_path: str
    imports: List[str] = field(default_factory=list)
    from_imports: List[str] = field(default_factory=list)

    def all_dependencies(self) -> Set[str]:
        """Returns the union of all imports and from_imports."""
        return set(self.imports) | set(self.from_imports)

@dataclass
class DependencyGraph:
    """Represents the complete dependency graph for a file or directory."""
    nodes: List[DependencyNode] = field(default_factory=list)
    total_modules: int = 0
    total_imports: int = 0
    total_from_imports: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_modules": self.total_modules,
            "total_imports": self.total_imports,
            "total_from_imports": self.total_from_imports,
            "nodes": [
                {
                    "module": n.module_path,
                    "imports": n.imports,
                    "from_imports": n.from_imports
                }
                for n in self.nodes
            ]
        }

    def to_dot(self) -> str:
        """Generates Graphviz DOT format representation (text only, no library required)."""
        lines = [
            "digraph dependencies {", "    rankdir=LR;",
            '    node [shape=box, style=filled, fillcolor=lightblue];',
        ]

        for node in self.nodes:
            safe_module = node.module_path.replace('"', '\\"')
            lines.append(f'    "{safe_module}";')
            for imp in node.imports:
                safe_imp = imp.replace('"', '\\"')
                lines.append(f'    "{safe_module}" -> "{safe_imp}";')
            for fimp in node.from_imports:
                safe_fimp = fimp.replace('"', '\\"')
                lines.append(f'    "{safe_module}" -> "{safe_fimp}" [style=dashed];')

        lines.append("}")
        return "\n".join(lines)

class _ImportVisitor(ast.NodeVisitor):
    """AST visitor that extracts all imports and from...import statements."""

    def __init__(self):
        self.imports: List[str] = []
        self.from_imports: List[str] = []

    def visit_Import(self, node: ast.Import):
        for alias in node.names:
            self.imports.append(alias.name)
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom):
        module = node.module or ""
        for alias in node.names:
            full_name = f"{module}.{alias.name}" if module else alias.name
            self.from_imports.append(full_name)
        self.generic_visit(node)

def analyze_code(source: str, module_path: str = "<string>") -> DependencyNode:
    """Analyzes Python source code and returns its dependencies."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return DependencyNode(module_path=module_path)

    visitor = _ImportVisitor()
    visitor.visit(tree)

    return DependencyNode(
        module_path=module_path,
        imports=visitor.imports,
        from_imports=visitor.from_imports
    )

def analyze_file(file_path: str) -> DependencyNode:
    """Analyzes a Python file and returns its dependencies."""
    path = Path(file_path)
    if not path.exists():
        return DependencyNode(module_path=file_path)
    try:
        source = path.read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError):
        return DependencyNode(module_path=file_path)
    return analyze_code(source, module_path=str(path))

def analyze_directory(dir_path: str, recursive: bool = True) -> DependencyGraph:
    """Analyzes all Python files in a directory and returns the complete dependency graph."""
    path = Path(dir_path)
    if not path.is_dir():
        return DependencyGraph()

    pattern = '**/*.py' if recursive else '*.py'
    nodes = []
    total_imports = 0
    total_from_imports = 0

    for py_file in path.glob(pattern):
        if '__pycache__' in str(py_file):
            continue
        node = analyze_file(str(py_file))
        nodes.append(node)
        total_imports += len(node.imports)
        total_from_imports += len(node.from_imports)

    return DependencyGraph(
        nodes=nodes,
        total_modules=len(nodes),
        total_imports=total_imports,
        total_from_imports=total_from_imports
    )
