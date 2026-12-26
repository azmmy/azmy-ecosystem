"""Isolated message bus: agents talk only through it, payloads are data only."""
import json
from typing import Any, Callable, Dict, List


class MessageTooLarge(ValueError):
    pass


class ResultRejected(ValueError):
    pass


class MessageBus:
    def __init__(self, max_bytes: int = 65536, sanitizer: Any = None):
        self._handlers: Dict[str, Callable[[dict], Any]] = {}
        self._max = max_bytes
        self._sanitizer = sanitizer

    def register(self, name: str, handler: Callable[[dict], Any]) -> None:
        if not isinstance(name, str) or not name:
            raise ValueError("agent name must be a non-empty string")
        if not callable(handler):
            raise TypeError("handler must be callable")
        self._handlers[name] = handler

    def unregister(self, name: str) -> None:
        self._handlers.pop(name, None)

    def names(self) -> List[str]:
        return sorted(self._handlers)

    def _data_only(self, v: Any, depth: int) -> None:
        if depth > 8:
            raise ResultRejected("result too deep")
        if isinstance(v, dict):
            for k, x in v.items():
                if not isinstance(k, str):
                    raise ResultRejected("result dict keys must be str")
                self._data_only(x, depth + 1)
        elif isinstance(v, (list, tuple)):
            for x in v:
                self._data_only(x, depth + 1)
        elif not (v is None or isinstance(v, (str, bool, int, float))):
            raise ResultRejected(f"result type {type(v).__name__} not allowed")

    def _check_result(self, result: Any) -> None:
        self._data_only(result, 1)
        size = len(json.dumps(result, sort_keys=True, ensure_ascii=False).encode("utf-8"))
        if size > self._max:
            raise MessageTooLarge(f"result {size} > {self._max} bytes")

    def send(self, target: str, payload: dict) -> Any:
        if not isinstance(payload, dict):
            raise TypeError("payload must be a dict")
        if target not in self._handlers:
            raise KeyError(f"unknown agent: {target}")
        if self._sanitizer is not None:
            self._sanitizer.sanitize(payload)
        size = len(json.dumps(payload, sort_keys=True, default=str, ensure_ascii=False).encode("utf-8"))
        if size > self._max:
            raise MessageTooLarge(f"{size} > {self._max} bytes")
        result = self._handlers[target](payload)
        if self._sanitizer is not None:
            self._check_result(result)
        return result
