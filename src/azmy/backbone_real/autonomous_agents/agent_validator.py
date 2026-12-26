"""
Agent Validator - مدقق الوكلاء
يتحقق من أمان وصحة كود الوكيل المولد قبل التسجيل.
Zero external dependencies.
"""
import ast
from typing import List, Dict, Any
from dataclasses import dataclass


@dataclass
class ValidationReport:
    is_valid: bool
    syntax_errors: List[str]
    security_warnings: List[str]
    recommendations: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "is_valid": self.is_valid,
            "syntax_errors": self.syntax_errors,
            "security_warnings": self.security_warnings,
            "recommendations": self.recommendations
        }


class AgentValidator:
    """مدقق شامل لكود الوكيل المولد"""

    def __init__(self):
        self._dangerous_patterns = [
            "eval(",
            "exec(",
            "os.system(",
            "subprocess.call(",
            "__import__(",
        ]

    def validate(self, code: str) -> ValidationReport:
        """التحقق الشامل من كود الوكيل"""
        syntax_errors = self._check_syntax(code)
        security_warnings = self._check_security(code)
        recommendations = self._generate_recommendations(code)

        is_valid = len(syntax_errors) == 0 and len(security_warnings) == 0

        return ValidationReport(
            is_valid=is_valid,
            syntax_errors=syntax_errors,
            security_warnings=security_warnings,
            recommendations=recommendations
        )

    def _check_syntax(self, code: str) -> List[str]:
        """التحقق من صحة بناء الجملة"""
        errors = []
        try:
            ast.parse(code)
        except SyntaxError as e:
            errors.append(f"Syntax error at line {e.lineno}: {e.msg}")
        return errors

    def _check_security(self, code: str) -> List[str]:
        """التحقق من الأنماط الخطرة"""
        warnings = []
        for pattern in self._dangerous_patterns:
            if pattern in code:
                warnings.append(f"Dangerous pattern detected: {pattern}")
        return warnings

    def _generate_recommendations(self, code: str) -> List[str]:
        """توليد توصيات تحسين"""
        recommendations = []

        if '"""' not in code and "'''" not in code:
            recommendations.append("Add docstrings to functions and classes")

        if "->" not in code and ":" not in code:
            recommendations.append("Consider adding type hints")

        return recommendations

    def is_safe_to_register(self, code: str) -> bool:
        """التحقق مما إذا كان الوكيل آمناً للتسجيل"""
        result = self.validate(code)
        return result.is_valid
