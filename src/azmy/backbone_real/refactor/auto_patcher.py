"""
Security & Performance Auto-Patcher.
Generates safe refactoring suggestions based on static analysis.
Zero external dependencies. Strictly read-only (Safe Mode).
"""
import ast
import re
from dataclasses import dataclass
from typing import List, Dict, Any

@dataclass
class PatchSuggestion:
    rule_id: str
    severity: str
    line_number: int
    original_code: str
    suggested_code: str
    description: str

class AutoPatcher:
    """Generates safe refactoring suggestions without modifying original files."""
    
    def __init__(self):
        self.suggestions: List[PatchSuggestion] = []

    def analyze_and_suggest(self, source: str, file_path: str = "<string>") -> List[PatchSuggestion]:
        self.suggestions = []
        lines = source.split('\n')
        
        try:
            tree = ast.parse(source)
        except SyntaxError:
            return self.suggestions

        for node in ast.walk(tree):
            # 1. Performance: type(x) == Y -> isinstance(x, Y)
            if isinstance(node, ast.Compare):
                if isinstance(node.left, ast.Call):
                    if isinstance(node.left.func, ast.Name) and node.left.func.id == 'type':
                        for op in node.ops:
                            if isinstance(op, (ast.Eq, ast.NotEq)):
                                orig_line = lines[node.lineno - 1].strip()
                                try:
                                    var_name = ast.unparse(node.left.args[0]) if node.left.args else "x"
                                    target_type = ast.unparse(node.comparators[0])
                                    suggested_check = f"isinstance({var_name}, {target_type})"
                                    if isinstance(op, ast.NotEq):
                                        suggested_check = f"not isinstance({var_name}, {target_type})"
                                    
                                    suggested_line = orig_line.replace(ast.unparse(node), suggested_check)
                                except Exception:
                                    suggested_line = "# Manual review required for isinstance conversion"
                                
                                self.suggestions.append(PatchSuggestion(
                                    rule_id="PERF102_PATCH",
                                    severity="LOW",
                                    line_number=node.lineno,
                                    original_code=orig_line,
                                    suggested_code=suggested_line,
                                    description="Use isinstance() instead of type() == for type checking"
                                ))
            
            # 2. Security: eval() -> ast.literal_eval()
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name) and node.func.id == 'eval':
                    orig_line = lines[node.lineno - 1].strip()
                    suggested = orig_line.replace('eval(', 'ast.literal_eval(')
                    self.suggestions.append(PatchSuggestion(
                        rule_id="SEC307_PATCH",
                        severity="HIGH",
                        line_number=node.lineno,
                        original_code=orig_line,
                        suggested_code=suggested,
                        description="Replace eval() with ast.literal_eval() for safe evaluation of literals"
                    ))

        # 3. Performance: String concatenation in loops (Regex heuristic)
        in_loop = False
        for i, line in enumerate(lines, 1):
            stripped = line.strip()
            if stripped.startswith(('for ', 'while ')):
                in_loop = True
            elif in_loop and stripped and not stripped.startswith('#'):
                match = re.search(r'(\w+)\s*\+=\s*(str\(|["\']|f["\'])', stripped)
                if match:
                    var_name = match.group(1)
                    self.suggestions.append(PatchSuggestion(
                        rule_id="PERF101_PATCH",
                        severity="MEDIUM",
                        line_number=i,
                        original_code=stripped,
                        suggested_code=f"# Consider collecting items in a list and using ''.join() instead of {var_name} += ...",
                        description="Potential inefficient string concatenation in loop"
                    ))
                # Simple heuristic to exit loop block
                if stripped and not stripped.startswith((' ', '\t', 'for ', 'while ')):
                    in_loop = False

        return self.suggestions

    def generate_diff_report(self, file_path: str) -> str:
        """Generates a readable report of all suggestions."""
        if not self.suggestions:
            return f"✅ No refactoring suggestions for {file_path}."
            
        lines = [f"--- Auto-Patch Report for {file_path} ---"]
        for s in self.suggestions:
            lines.append(f"\n[{s.severity}] {s.rule_id} at line {s.line_number}")
            lines.append(f"Description: {s.description}")
            lines.append(f"- Original:  {s.original_code}")
            lines.append(f"+ Suggested: {s.suggested_code}")
            
        return "\n".join(lines)

# Default global auto-patcher instance
auto_patcher = AutoPatcher()
