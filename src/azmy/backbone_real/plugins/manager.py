from pathlib import Path

from collections import defaultdict
import importlib.util
from typing import Any, Callable, Dict, List


class PluginManager:
    def __init__(self) -> None:
        self.plugins: Dict[str, Any] = {}
        self.hooks: Dict[str, List[Callable[..., Any]]] = defaultdict(list)

    def register_hook(self, event: str, callback: Callable[..., Any]) -> None:
        self.hooks[event].append(callback)

    def emit(self, event: str, *args: Any, **kwargs: Any) -> List[Any]:
        return [cb(*args, **kwargs) for cb in self.hooks.get(event, [])]

    def load_plugin(self, plugin_path: str, name: str | None = None) -> Any:
        path = Path(plugin_path)
        mod_name = name or path.stem
        spec = importlib.util.spec_from_file_location(mod_name, path)
        if spec is None or spec.loader is None:
            raise ImportError(f"Cannot load plugin from {plugin_path}")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        if hasattr(module, "register"):
            module.register(self)
        self.plugins[mod_name] = module
        return module
