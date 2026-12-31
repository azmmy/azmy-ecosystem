"""
Zero-Dependency Structured Logger.
Outputs JSON lines to stderr and optionally to a file.
Strictly uses built-in modules: json, datetime, pathlib, sys.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

class StructuredLogger:
    """Lightweight, JSON-based logger for backbone agents."""

    def __init__(self, name: str, log_file: Optional[str] = None):
        self.name = name
        self.log_file = Path(log_file) if log_file else None
        if self.log_file:
            self.log_file.parent.mkdir(parents=True, exist_ok=True)

    def _log(self, level: str, message: str, **kwargs: Any) -> None:
        record: Dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": level,
            "logger": self.name,
            "message": message
        }
        # Safely merge extra kwargs, converting non-serializable objects to string
        primitive_types = (str, int, float, bool, list, dict, type(None))
        record.update(
            {
                k: str(v) if not isinstance(v, primitive_types) else v
                for k, v in kwargs.items()
            }
        )

        json_line = json.dumps(record, ensure_ascii=False)
        print(json_line, file=sys.stderr)

        if self.log_file:
            with self.log_file.open("a", encoding="utf-8") as f:
                f.write(json_line + "\n")

    def info(self, message: str, **kwargs: Any) -> None:
        self._log("INFO", message, **kwargs)

    def warning(self, message: str, **kwargs: Any) -> None:
        self._log("WARNING", message, **kwargs)

    def error(self, message: str, **kwargs: Any) -> None:
        self._log("ERROR", message, **kwargs)

# Default global logger instance
logger = StructuredLogger("backbone_agents")
