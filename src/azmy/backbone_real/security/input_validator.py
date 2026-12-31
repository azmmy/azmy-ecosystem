"""
Input Validator - مدقق مدخلات صارم
يحمي النظام من هجمات XSS, SQL Injection, Path Traversal.
Zero external dependencies. Uses only built-in 're' module.
"""
import re
from typing import List, Dict, Any
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class ValidationResult:
    is_valid: bool
    threats_detected: List[str] = field(default_factory=list)
    sanitized_value: str = ""
    timestamp: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "is_valid": self.is_valid,
            "threats_detected": self.threats_detected,
            "sanitized_value": self.sanitized_value,
            "timestamp": self.timestamp.isoformat()
        }


class InputValidator:
    """مدقق مدخلات صارم يحمي من التهديدات الشائعة"""

    # أنماط التهديدات (Threat Patterns)
    XSS_PATTERNS = [
        re.compile(r"<script.*?>.*?</script>", re.IGNORECASE | re.DOTALL),
        re.compile(r"javascript:", re.IGNORECASE),
        re.compile(r"on\w+\s*=", re.IGNORECASE),
        re.compile(r"<\s*iframe", re.IGNORECASE),
        re.compile(r"<\s*object", re.IGNORECASE),
        re.compile(r"<\s*embed", re.IGNORECASE),
    ]

    SQLI_PATTERNS = [
        re.compile(
        r"(\b(union|select|insert|update|delete|drop|alter|create)\b.*"
        r"\b(from|into|table|database)\b)",
        re.IGNORECASE,
    ),
        re.compile(r"(--|#|/\*).*$", re.MULTILINE),
        re.compile(r"(\b(or|and)\b\s+\d+\s*=\s*\d+)", re.IGNORECASE),
        re.compile(r"'\s*(or|and)\s+'", re.IGNORECASE),
        re.compile(r";\s*(drop|delete|update|insert)", re.IGNORECASE),
    ]

    PATH_TRAVERSAL_PATTERNS = [
        re.compile(r"\.\./"),
        re.compile(r"\.\.\\"),
        re.compile(r"%2e%2e[/\\]", re.IGNORECASE),
        re.compile(r"%252e%252e[/\\]", re.IGNORECASE),
    ]

    MAX_INPUT_LENGTH = 10000

    def validate(self, value: str, check_types: List[str] = None) -> ValidationResult:
        """
        التحقق من المدخل ضد التهديدات المحددة.
        check_types: ["xss", "sqli", "path_traversal"] أو None للكل
        """
        if not isinstance(value, str):
            return ValidationResult(
                is_valid=False,
                threats_detected=["invalid_type"],
                sanitized_value=""
            )

        if len(value) > self.MAX_INPUT_LENGTH:
            return ValidationResult(
                is_valid=False,
                threats_detected=["exceeds_max_length"],
                sanitized_value=value[:100]
            )

        threats: List[str] = []
        types_to_check = check_types or ["xss", "sqli", "path_traversal"]

        if "xss" in types_to_check:
            for pattern in self.XSS_PATTERNS:
                if pattern.search(value):
                    threats.append("xss_detected")
                    break

        if "sqli" in types_to_check:
            for pattern in self.SQLI_PATTERNS:
                if pattern.search(value):
                    threats.append("sqli_detected")
                    break

        if "path_traversal" in types_to_check:
            for pattern in self.PATH_TRAVERSAL_PATTERNS:
                if pattern.search(value):
                    threats.append("path_traversal_detected")
                    break

        sanitized = self.sanitize(value) if not threats else ""

        return ValidationResult(
            is_valid=len(threats) == 0,
            threats_detected=threats,
            sanitized_value=sanitized
        )

    def sanitize(self, value: str) -> str:
        """تعقيم المدخل بإزالة الأحرف الخطرة"""
        if not isinstance(value, str):
            return ""
        # إزالة علامات HTML
        result = re.sub(r"<[^>]*>", "", value)
        # ترميز الأحرف الخاصة
        result = result.replace("&", "&amp;")
        result = result.replace("<", "&lt;")
        result = result.replace(">", "&gt;")
        result = result.replace('"', "&quot;")
        result = result.replace("'", "&#x27;")
        return result

    def validate_batch(self, values: List[str], check_types: List[str] = None) -> List[ValidationResult]:
        """التحقق من مجموعة مدخلات"""
        return [self.validate(v, check_types) for v in values]

    def get_statistics(self, results: List[ValidationResult]) -> Dict[str, Any]:
        """إحصائيات نتائج التحقق"""
        total = len(results)
        valid = sum(1 for r in results if r.is_valid)
        threat_counts: Dict[str, int] = {}
        for r in results:
            for t in r.threats_detected:
                threat_counts[t] = threat_counts.get(t, 0) + 1
        return {
            "total": total,
            "valid": valid,
            "invalid": total - valid,
            "threat_breakdown": threat_counts
        }
