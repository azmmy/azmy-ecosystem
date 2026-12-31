import re
from pathlib import Path
from typing import Dict, List


class AgentGenerator:
    def __init__(self, root: str = ".") -> None:
        self.root = Path(root)

    def _slug(self, name: str) -> str:
        s = re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()
        return re.sub(r"[^a-z0-9_]+", "_", s).strip("_")

    def generate(self, name: str, capabilities: List[str] | None = None) -> Dict[str, str]:
        caps = capabilities or []
        slug = self._slug(name)
        class_name = re.sub(r"[^A-Za-z0-9]", "", name) or "GeneratedAgent"
        agent_file = self.root / f"src/backbone_agents/agents/specialists/{slug}.py"
        test_file = self.root / f"tests/test_{slug}.py"
        doc_file = self.root / f"docs/{slug}.md"
        for f in (agent_file, test_file, doc_file):
            f.parent.mkdir(parents=True, exist_ok=True)
        agent_file.write_text(
            f"class {class_name}:\n    capabilities = {caps!r}\n\n"
            f"    def run(self, task: str) -> dict:\n"
            f"        return {{\"agent\": {class_name!r}, \"task\": task, \"capabilities\": self.capabilities}}\n",
            encoding="utf-8",
        )
        test_file.write_text(
            f"from backbone_agents.agents.specialists.{slug} import {class_name}\n\n\n"
            f"def test_{slug}_run():\n    ag = {class_name}()\n"
            f"    out = ag.run('ping')\n    assert out[\'agent\'] == {class_name!r}\n",
            encoding="utf-8",
        )
        doc_file.write_text(f"# {class_name}\n\n- **Capabilities:** {", ".join(caps) or "general"}\n", encoding="utf-8")
        return {"agent": str(agent_file), "test": str(test_file), "doc": str(doc_file)}
