"""
Strict Contract Validator.
Validates agent configuration JSON against a strict internal schema.
Zero external dependencies. Strictly lazy-loaded.
"""
import json
import pathlib
from typing import Any, Dict, List, Tuple

class ValidationError(Exception):
    """Exception raised for validation errors."""
    pass

class ContractValidator:
    """Validates agent contracts against a strict, built-in schema."""

    def __init__(self):
        self.schema = {
            "required": ["name", "version", "agents"],
            "types": {
                "name": str,
                "version": str,
                "agents": list
            },
            "agent_schema": {
                "required": ["name", "description"],
                "types": {
                    "name": str,
                    "description": str,
                    "tools": list
                }
            }
        }

    def validate(self, contract: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Validates the contract dictionary. Returns (is_valid, errors)."""
        errors = []

        # Check top-level required fields
        for field in self.schema["required"]:
            if field not in contract:
                errors.append(f"Missing required top-level field: '{field}'")

        # Check top-level types
        for field, expected_type in self.schema["types"].items():
            if field in contract and not isinstance(contract[field], expected_type):
                errors.append(
                    f"Invalid type for '{field}': "
                    f"expected {expected_type.__name__}, "
                    f"got {type(contract[field]).__name__}"
                )

        # Validate agents array
        if "agents" in contract and isinstance(contract["agents"], list):
            for i, agent in enumerate(contract["agents"]):
                if not isinstance(agent, dict):
                    errors.append(f"Agent at index {i} must be an object/dict")
                    continue

                for field in self.schema["agent_schema"]["required"]:
                    if field not in agent:
                        errors.append(f"Agent at index {i} missing required field: '{field}'")

                for field, expected_type in self.schema["agent_schema"]["types"].items():
                    if field in agent and not isinstance(agent[field], expected_type):
                        errors.append(
                    f"Agent at index {i} has invalid type for '{field}': "
                    f"expected {expected_type.__name__}"
                )

        return len(errors) == 0, errors

    def validate_file(self, file_path: str) -> Tuple[bool, List[str]]:
        """Validates a JSON file containing a contract."""
        path = pathlib.Path(file_path)
        if not path.exists():
            return False, [f"File not found: {file_path}"]

        try:
            with open(path, 'r', encoding='utf-8') as f:
                contract = json.load(f)
        except json.JSONDecodeError as e:
            return False, [f"Invalid JSON format: {str(e)}"]
        except Exception as e:
            return False, [f"Failed to read file: {str(e)}"]

        return self.validate(contract)

# Default global validator instance
validator = ContractValidator()
