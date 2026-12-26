"""Schema allow-list sanitizer. Content is data only: never evaluated."""
from typing import Any, Dict, List, Optional


class MessageRejected(ValueError):
    def __init__(self, reasons: List[str]):
        super().__init__("; ".join(reasons))
        self.reasons = reasons


class MessageSanitizer:
    def __init__(self, schema: Dict[str, type], max_depth: int = 4,
                 max_str: int = 4096, text_validator: Optional[Any] = None,
                 text_check_types: Optional[List[str]] = None):
        self._schema = dict(schema)
        self._max_depth = max_depth
        self._max_str = max_str
        self._tv = text_validator
        self._ct = text_check_types

    def _walk(self, v: Any, depth: int, path: str, bad: List[str]) -> None:
        if depth > self._max_depth:
            bad.append(f"{path}: too deep")
        elif isinstance(v, str):
            if len(v) > self._max_str:
                bad.append(f"{path}: string too long")
            elif self._tv is not None:
                r = (self._tv.validate(v) if self._ct is None
                     else self._tv.validate(v, check_types=self._ct))
                if not r.is_valid:
                    bad.append(f"{path}: {','.join(r.threats_detected)}")
        elif isinstance(v, dict):
            for k in v:
                self._walk(v[k], depth + 1, f"{path}.{k}", bad)
        elif isinstance(v, (list, tuple)):
            for i, x in enumerate(v):
                self._walk(x, depth + 1, f"{path}[{i}]", bad)
        elif not (v is None or isinstance(v, (bool, int, float))):
            bad.append(f"{path}: type {type(v).__name__} not allowed")

    def check(self, payload: Any) -> List[str]:
        if not isinstance(payload, dict):
            return ["payload must be a dict"]
        bad: List[str] = []
        for k in sorted(payload):
            if k not in self._schema:
                bad.append(f"{k}: field not allowed")
            elif not isinstance(payload[k], self._schema[k]):
                bad.append(f"{k}: expected {self._schema[k].__name__}")
            else:
                self._walk(payload[k], 1, k, bad)
        return bad

    def sanitize(self, payload: Any) -> dict:
        bad = self.check(payload)
        if bad:
            raise MessageRejected(bad)
        return payload
