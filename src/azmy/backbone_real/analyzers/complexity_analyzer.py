"""
Code Complexity Analyzer.
Calculates Cyclomatic Complexity (McCabe) and Cognitive Complexity (SonarSource).
Strictly uses Python's built-in ast module. No external dependencies.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Dict, Any


@dataclass
class FunctionMetrics:
    """Metrics for a single function/method."""
    name: str
    line_number: int
    cyclomatic_complexity: int
    cognitive_complexity: int
    lines_of_code: int
    max_nesting: int


@dataclass
class FileMetrics:
    """Metrics for a Python file."""
    file_path: str
    functions: List[FunctionMetrics] = field(default_factory=list)
    total_cc: int = 0
    total_cogc: int = 0
    total_loc: int = 0
    classes: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "file_path": self.file_path,
            "classes": self.classes,
            "functions": len(self.functions),
            "total_cc": self.total_cc,
            "total_cogc": self.total_cogc,
            "total_loc": self.total_loc,
            "avg_cc": round(self.total_cc / max(1, len(self.functions)), 2),
            "avg_cogc": round(self.total_cogc / max(1, len(self.functions)), 2),
            "details": [
                {
                    "name": f.name,
                    "line": f.line_number,
                    "cc": f.cyclomatic_complexity,
                    "cogc": f.cognitive_complexity,
                    "loc": f.lines_of_code,
                    "max_nesting": f.max_nesting,
                }
                for f in self.functions
            ]
        }


def _make_complexity_visitor(ast_mod):
    class _ComplexityVisitor(ast_mod.NodeVisitor):
        """AST visitor that calculates both CC and Cognitive Complexity using standard visit_* pattern."""

        def __init__(self):
            self.functions: List[FunctionMetrics] = []
            self._nesting_level = 0
            self._max_nesting = 0
            self._cc = 1
            self._cogc = 0
            self._func_start_line = 0
            self._func_end_line = 0

        def visit_FunctionDef(self, node):
            self._analyze_function(node)

        def visit_AsyncFunctionDef(self, node):
            self._analyze_function(node)

        def _analyze_function(self, node):
            prev_nesting = self._nesting_level
            prev_max = self._max_nesting
            prev_cc = self._cc
            prev_cogc = self._cogc
            prev_start = self._func_start_line
            prev_end = self._func_end_line

            self._nesting_level = 0
            self._max_nesting = 0
            self._cc = 1
            self._cogc = 0
            self._func_start_line = node.lineno
            self._func_end_line = node.end_lineno or node.lineno

            for child in node.body:
                self.visit(child)

            self.functions.append(FunctionMetrics(
                name=node.name,
                line_number=node.lineno,
                cyclomatic_complexity=self._cc,
                cognitive_complexity=self._cogc,
                lines_of_code=self._func_end_line - self._func_start_line + 1,
                max_nesting=self._max_nesting,
            ))

            self._nesting_level = prev_nesting
            self._max_nesting = prev_max
            self._cc = prev_cc
            self._cogc = prev_cogc
            self._func_start_line = prev_start
            self._func_end_line = prev_end

        def visit_If(self, node):
            self._cc += 1
            self._cogc += (1 + self._nesting_level)
            self._nesting_level += 1
            if self._nesting_level > self._max_nesting:
                self._max_nesting = self._nesting_level
            self.generic_visit(node)  # Visits test, body, orelse correctly
            self._nesting_level -= 1

        def visit_IfExp(self, node):
            self._cc += 1
            self._cogc += 1
            self.generic_visit(node)

        def visit_While(self, node):
            self._cc += 1
            self._cogc += (1 + self._nesting_level)
            self._nesting_level += 1
            if self._nesting_level > self._max_nesting:
                self._max_nesting = self._nesting_level
            self.generic_visit(node)
            self._nesting_level -= 1

        def visit_For(self, node):
            self._cc += 1
            self._cogc += (1 + self._nesting_level)
            self._nesting_level += 1
            if self._nesting_level > self._max_nesting:
                self._max_nesting = self._nesting_level
            self.generic_visit(node)
            self._nesting_level -= 1

        def visit_ExceptHandler(self, node):
            self._cc += 1
            self._cogc += (1 + self._nesting_level)
            self._nesting_level += 1
            if self._nesting_level > self._max_nesting:
                self._max_nesting = self._nesting_level
            self.generic_visit(node)
            self._nesting_level -= 1

        def visit_With(self, node):
            self._cc += 1
            self._cogc += 1
            self.generic_visit(node)

        def visit_Assert(self, node):
            self._cc += 1
            self._cogc += 1
            self.generic_visit(node)

        def visit_BoolOp(self, node):
            self._cc += len(node.values) - 1
            self._cogc += len(node.values) - 1
            self.generic_visit(node)

    return _ComplexityVisitor()


def analyze_code(source: str, file_path: str = "<string>") -> FileMetrics:
    """Analyzes Python source code and returns complexity metrics."""
    import ast

    try:
        tree = ast.parse(source)
    except SyntaxError:
        return FileMetrics(file_path=file_path)

    visitor = _make_complexity_visitor(ast)
    visitor.visit(tree)

    classes = sum(1 for node in ast.walk(tree) if isinstance(node, ast.ClassDef))
    total_loc = len([line for line in source.split('\n')
                     if line.strip() and not line.strip().startswith('#')])

    return FileMetrics(
        file_path=file_path,
        functions=visitor.functions,
        total_cc=sum(f.cyclomatic_complexity for f in visitor.functions),
        total_cogc=sum(f.cognitive_complexity for f in visitor.functions),
        total_loc=total_loc,
        classes=classes,
    )


def analyze_file(file_path: str) -> FileMetrics:
    """Analyzes a Python file and returns complexity metrics."""
    path = Path(file_path)
    if not path.exists():
        return FileMetrics(file_path=file_path)
    try:
        source = path.read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError):
        return FileMetrics(file_path=file_path)
    return analyze_code(source, file_path=str(path))


def analyze_directory(dir_path: str, recursive: bool = True) -> List[FileMetrics]:
    """Analyzes all Python files in a directory."""
    path = Path(dir_path)
    if not path.is_dir():
        return []

    pattern = '**/*.py' if recursive else '*.py'
    results = []
    for py_file in path.glob(pattern):
        if '__pycache__' in str(py_file):
            continue
        results.append(analyze_file(str(py_file)))
    return results
