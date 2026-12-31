"""
Performance Anti-Pattern Profiler.
Detects common performance anti-patterns using built-in ast module.
Zero external dependencies. Strictly lazy-loaded.
"""
import ast
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Dict, Any

@dataclass
class PerformanceFinding:
    """Represents a single performance finding."""
    severity: str  # 'HIGH', 'MEDIUM', 'LOW'
    rule_id: str
    description: str
    line_number: int
    code_snippet: str

@dataclass
class PerformanceReport:
    """Represents the performance report for a file."""
    file_path: str
    findings: List[PerformanceFinding] = field(default_factory=list)
    total_findings: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "file_path": self.file_path,
            "total_findings": self.total_findings,
            "findings": [
                {
                    "severity": f.severity,
                    "rule_id": f.rule_id,
                    "description": f.description,
                    "line": f.line_number,
                    "snippet": f.code_snippet,
                }
                for f in self.findings
            ]
        }

class _PerformanceVisitor(ast.NodeVisitor):
    """AST visitor that detects performance anti-patterns."""

    def __init__(self, source_lines: List[str]):
        self.findings: List[PerformanceFinding] = []
        self.source_lines = source_lines
        self._in_loop = False

    def _add_finding(self, severity: str, rule_id: str, description: str, node: ast.AST):
        snippet = self.source_lines[node.lineno - 1].strip() if node.lineno <= len(self.source_lines) else ""
        self.findings.append(PerformanceFinding(
            severity=severity,
            rule_id=rule_id,
            description=description,
            line_number=node.lineno,
            code_snippet=snippet
        ))

    def visit_For(self, node: ast.For):
        prev_in_loop = self._in_loop
        self._in_loop = True
        self.generic_visit(node)
        self._in_loop = prev_in_loop

    def visit_While(self, node: ast.While):
        prev_in_loop = self._in_loop
        self._in_loop = True
        # Detect len() in while condition (potential redundant call)
        if isinstance(node.test, ast.Compare):
            if isinstance(node.test.left, ast.Call):
                if isinstance(node.test.left.func, ast.Name) and node.test.left.func.id == 'len':
                    self._add_finding(
                        "LOW",
                        "PERF103",
                        "Calling len() in while condition may be redundant "
                        "if the collection size doesn't change",
                        node.test,
                    )
        self.generic_visit(node)
        self._in_loop = prev_in_loop

    def visit_AugAssign(self, node: ast.AugAssign):
        # Detect string concatenation in loops: s += "..."
        if self._in_loop and isinstance(node.op, ast.Add):
            # Heuristic: if target is a Name and we are in a loop, flag it as potential string concat
            if isinstance(node.target, ast.Name):
                self._add_finding(
                    "MEDIUM",
                    "PERF101",
                    "Potential inefficient string concatenation in loop "
                    "(consider using ''.join())",
                    node,
                )
        self.generic_visit(node)

    def visit_Compare(self, node: ast.Compare):
        # Detect type(x) == Y
        if isinstance(node.left, ast.Call):
            if isinstance(node.left.func, ast.Name) and node.left.func.id == 'type':
                for op in node.ops:
                    if isinstance(op, (ast.Eq, ast.NotEq)):
                        self._add_finding(
                        "LOW",
                        "PERF102",
                        "Use isinstance() instead of type() == for type checking",
                        node,
                    )
                        break
        self.generic_visit(node)



def profile_code(source: str, file_path: str = "<string>") -> PerformanceReport:
    """Profiles Python source code for performance anti-patterns."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return PerformanceReport(file_path=file_path)

    source_lines = source.split('\n')
    visitor = _PerformanceVisitor(source_lines)
    visitor.visit(tree)

    return PerformanceReport(
        file_path=file_path,
        findings=visitor.findings,
        total_findings=len(visitor.findings)
    )

def profile_file(file_path: str) -> PerformanceReport:
    """Profiles a Python file for performance anti-patterns."""
    path = Path(file_path)
    if not path.exists():
        return PerformanceReport(file_path=file_path)
    try:
        source = path.read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError):
        return PerformanceReport(file_path=file_path)
    return profile_code(source, file_path=str(path))

def profile_directory(dir_path: str, recursive: bool = True) -> List[PerformanceReport]:
    """Profiles all Python files in a directory for performance anti-patterns."""
    path = Path(dir_path)
    if not path.is_dir():
        return []

    pattern = '**/*.py' if recursive else '*.py'
    results = []
    for py_file in path.glob(pattern):
        if '__pycache__' in str(py_file):
            continue
        results.append(profile_file(str(py_file)))
    return results
