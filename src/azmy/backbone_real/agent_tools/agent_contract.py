"""
Agent Contract - عقد الوكيل
يحدد بشكل صارم المدخلات والمخرجات المطلوبة لأي أداة وكيلية.
Zero external dependencies.
"""
from typing import Any, Dict, List
from dataclasses import dataclass, field


@dataclass
class ContractField:
    name: str
    field_type: str  # e.g., "str", "int", "dict", "list"
    required: bool = True
    description: str = ""


@dataclass
class AgentContract:
    tool_name: str
    input_schema: List[ContractField] = field(default_factory=list)
    output_schema: List[ContractField] = field(default_factory=list)
    description: str = ""

    def validate_input(self, kwargs: Dict[str, Any]) -> Dict[str, Any]:
        """التحقق من صحة المدخلات مقابل العقد"""
        errors = []
        validated = {}

        # التحقق من الحقول المطلوبة
        required_fields = {f.name for f in self.input_schema if f.required}
        provided_fields = set(kwargs.keys())

        missing = required_fields - provided_fields
        if missing:
            errors.append(f"Missing required fields: {', '.join(missing)}")

        # التحقق من الأنواع
        for field_def in self.input_schema:
            if field_def.name in kwargs:
                value = kwargs[field_def.name]
                expected_type = self._get_python_type(field_def.field_type)
                if not isinstance(value, expected_type):
                    errors.append(
                        f"Invalid type for '{field_def.name}': "
                        f"expected {field_def.field_type}, "
                        f"got {type(value).__name__}"
                    )
                else:
                    validated[field_def.name] = value

        if errors:
            joined = "; ".join(errors)
            raise ValueError(
                f"Contract validation failed for '{self.tool_name}': "
                f"{joined}"
            )

        return validated

    def _get_python_type(self, type_str: str) -> type:
        type_map = {
            "str": str,
            "int": int,
            "float": float,
            "bool": bool,
            "dict": dict,
            "list": list
        }
        return type_map.get(type_str, str)
