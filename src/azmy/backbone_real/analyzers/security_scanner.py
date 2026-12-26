"""
Security Vulnerability Scanner.
Detects common security anti-patterns using built-in ast and re modules.
Zero external dependencies. Strictly lazy-loaded.
"""
import ast
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Dict, Any, Optional

@dataclass
class SecurityFinding:
    """Represents a single security finding."""
    severity: str  # 'HIGH', 'MEDIUM', 'LOW'
    rule_id: str
    description: str
    line_number: int
    code_snippet: str

@dataclass
class SecurityReport:
    """Represents the security report for a file."""
    file_path: str
    findings: List[SecurityFinding] = field(default_factory=list)
    total_findings: int = 0
    high_severity: int = 0
    medium_severity: int = 0
    low_severity: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "file_path": self.file_path,
            "total_findings": self.total_findings,
            "severity_breakdown": {
                "high": self.high_severity,
                "medium": self.medium_severity,
                "low": self.low_severity,
            },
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

class _SecurityVisitor(ast.NodeVisitor):
    """AST visitor that detects security anti-patterns."""

    def __init__(self, source_lines: List[str]):
        self.findings: List[SecurityFinding] = []
        self.source_lines = source_lines

    def _add_finding(self, severity: str, rule_id: str, description: str, node: ast.AST):
        snippet = self.source_lines[node.lineno - 1].strip() if node.lineno <= len(self.source_lines) else ""
        self.findings.append(SecurityFinding(
            severity=severity,
            rule_id=rule_id,
            description=description,
            line_number=node.lineno,
            code_snippet=snippet
        ))

    def visit_Call(self, node: ast.Call):
        # Check for unsafe execution: eval, exec
        if isinstance(node.func, ast.Name) and node.func.id in ('eval', 'exec'):
            self._add_finding("HIGH", "B307", f"Use of unsafe function '{node.func.id}'", node)
        
        # Check for subprocess with shell=True
        if isinstance(node.func, ast.Attribute) and node.func.attr in ('call', 'run', 'Popen'):
            for kw in node.keywords:
                if kw.arg == 'shell' and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                    self._add_finding("HIGH", "B604", "subprocess call with shell=True", node)
                    break

        # Check for weak hashing: hashlib.md5, hashlib.sha1
        if isinstance(node.func, ast.Attribute) and node.func.attr in ('md5', 'sha1'):
            if isinstance(node.func.value, ast.Name) and node.func.value.id == 'hashlib':
                self._add_finding("MEDIUM", "B303", f"Use of weak hash algorithm: {node.func.attr}", node)

        self.generic_visit(node)

    def visit_Assign(self, node: ast.Assign):
        # Check for hardcoded secrets (simple regex on the line)
        line_text = self.source_lines[node.lineno - 1].strip() if node.lineno <= len(self.source_lines) else ""
        secret_patterns = [
            r'(?i)(password|passwd|pwd|api_key|apikey|secret|token)\s*=\s*["\'][^"\']+["\']'
        ]
        for pattern in secret_patterns:
            if re.search(pattern, line_text):
                self._add_finding("HIGH", "B105", "Potential hardcoded secret detected", node)
                break
        
        self.generic_visit(node)

def scan_code(source: str, file_path: str = "<string>") -> SecurityReport:
    """Scans Python source code for security vulnerabilities."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return SecurityReport(file_path=file_path)

    source_lines = source.split('\n')
    visitor = _SecurityVisitor(source_lines)
    visitor.visit(tree)

    report = SecurityReport(
        file_path=file_path,
        findings=visitor.findings,
        total_findings=len(visitor.findings)
    )
    
    for f in visitor.findings:
        if f.severity == "HIGH":
            report.high_severity += 1
        elif f.severity == "MEDIUM":
            report.medium_severity += 1
        else:
            report.low_severity += 1
            
    return report

def scan_file(file_path: str) -> SecurityReport:
    """Scans a Python file for security vulnerabilities."""
    path = Path(file_path)
    if not path.exists():
        return SecurityReport(file_path=file_path)
    try:
        source = path.read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError):
        return SecurityReport(file_path=file_path)
    return scan_code(source, file_path=str(path))

def scan_directory(dir_path: str, recursive: bool = True) -> List[SecurityReport]:
    """Scans all Python files in a directory for security vulnerabilities."""
    path = Path(dir_path)
    if not path.is_dir():
        return []

    pattern = '**/*.py' if recursive else '*.py'
    results = []
    for py_file in path.glob(pattern):
        if '__pycache__' in str(py_file):
            continue
        results.append(scan_file(str(py_file)))
    return results
