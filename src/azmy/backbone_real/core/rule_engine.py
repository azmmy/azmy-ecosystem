"""
Lightweight Rule Engine.
Safely evaluates boolean expressions using built-in ast module.
Zero external dependencies. Strictly safe (no function calls or attribute access allowed).
"""
import ast
from typing import Any, Dict

class RuleEvaluationError(Exception):
    """Raised when a rule contains unsafe or unsupported operations."""
    pass

class RuleEngine:
    """Evaluates simple logical rules against a given context."""
    
    # Allowed AST node types for safe evaluation
    _ALLOWED_NODES = (
        ast.Expression, ast.BoolOp, ast.And, ast.Or,
        ast.Compare, ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE,
        ast.Name, ast.Constant, ast.Load
    )

    def evaluate(self, expression: str, context: Dict[str, Any]) -> bool:
        """
        Safely evaluates a boolean expression against a context dictionary.
        """
        try:
            tree = ast.parse(expression, mode='eval')
        except SyntaxError as e:
            raise RuleEvaluationError(f"Invalid syntax in rule: {e}")
            
        self._validate_tree(tree)
        return bool(self._eval_node(tree.body, context))

    def _validate_tree(self, tree: ast.AST) -> None:
        """Recursively validates that the AST contains only allowed, safe nodes."""
        if not isinstance(tree, self._ALLOWED_NODES):
            raise RuleEvaluationError(f"Unsafe or unsupported operation detected: {type(tree).__name__}")
            
        for child in ast.iter_child_nodes(tree):
            self._validate_tree(child)

    def _eval_node(self, node: ast.AST, context: Dict[str, Any]) -> Any:
        """Evaluates a validated AST node."""
        if isinstance(node, ast.Constant):
            return node.value
        elif isinstance(node, ast.Name):
            if node.id not in context:
                raise RuleEvaluationError(f"Variable '{node.id}' not found in context")
            return context[node.id]
        elif isinstance(node, ast.BoolOp):
            if isinstance(node.op, ast.And):
                return all(self._eval_node(v, context) for v in node.values)
            elif isinstance(node.op, ast.Or):
                return any(self._eval_node(v, context) for v in node.values)
        elif isinstance(node, ast.Compare):
            left = self._eval_node(node.left, context)
            for op, comparator in zip(node.ops, node.comparators):
                right = self._eval_node(comparator, context)
                if isinstance(op, ast.Eq) and not (left == right):
                    return False
                elif isinstance(op, ast.NotEq) and not (left != right):
                    return False
                elif isinstance(op, ast.Lt) and not (left < right):
                    return False
                elif isinstance(op, ast.LtE) and not (left <= right):
                    return False
                elif isinstance(op, ast.Gt) and not (left > right):
                    return False
                elif isinstance(op, ast.GtE) and not (left >= right):
                    return False
            return True
            
        raise RuleEvaluationError(f"Unsupported node type during evaluation: {type(node).__name__}")

# Default global rule engine instance
rule_engine = RuleEngine()
