#!/usr/bin/env python3
"""Idempotent patcher for azmy swarm dispatch compatibility and tests."""

from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLI_PATH = ROOT / "src/azmy/cli.py"
TEST_PATH = ROOT / "tests/test_cli.py"

HELPER_MARKER = "def _invoke_swarm_sender("
HELPER_CODE = '''def _invoke_swarm_sender(sender: Any, goal: str) -> Any:
    """Invoke a swarm bus sender whether it expects (goal) or (target, payload)."""
    payload = {"goal": goal}
    try:
        sig = inspect.signature(sender)
    except (TypeError, ValueError):
        return sender(goal)

    params = [
        p
        for p in sig.parameters.values()
        if p.kind
        in (
            inspect.Parameter.POSITIONAL_ONLY,
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
        )
    ]
    required_positional = [
        p for p in params if p.default is inspect.Parameter.empty
    ]

    if len(required_positional) >= 2 or len(params) >= 2:
        return sender(goal, payload)
    return sender(goal)
'''

KEYERROR_SNIPPET = (
    "            if isinstance(exc, KeyError):\n"
    '                print(f"Error: unknown swarm target: {exc}", file=sys.stderr)\n'
    "                return 1\n"
)

TEST_NAME = "def test_swarm_dispatch_unknown_target_keyerror_returns_1("
TEST_CODE = """

def test_swarm_dispatch_unknown_target_keyerror_returns_1(monkeypatch, capsys):
    import base64
    import sys
    import types
    from azmy import cli

    monkeypatch.setenv(
        "AZMY_SWARM_BUS_SECRET",
        base64.b64encode(b"env-secret").decode("ascii"),
    )

    class FakeBus:
        def __init__(self, max_bytes=65536):
            self.max_bytes = max_bytes
            self.sanitizer = None

        def send(self, target, payload):
            raise KeyError(f"unknown agent: {target}")

    mod = types.ModuleType("azmy.backbone_real.multi_agent.bus")
    mod.MessageBus = FakeBus
    monkeypatch.setitem(sys.modules, "azmy.backbone_real.multi_agent.bus", mod)

    rc = cli._cmd_swarm(
        "dispatch",
        goal="audit release artifacts",
        bus_module="azmy.backbone_real.multi_agent.bus",
        as_json=True,
    )
    captured = capsys.readouterr()

    assert rc == 1
    assert "unknown swarm target" in captured.err
    assert "audit release artifacts" in captured.err
"""


def patch_cli(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    original = text

    # Remove accidental local import inside show_bridge_status if present
    text = text.replace(
        "    import inspect\n    import json\n",
        "    import json\n",
        1,
    )

    # Ensure top-level import inspect
    if "\nimport inspect\n" not in text and not text.startswith("import inspect\n"):
        if "\nimport json\n" in text:
            text = text.replace("\nimport json\n", "\nimport inspect\nimport json\n", 1)
        else:
            text = "import inspect\n" + text

    if HELPER_MARKER not in text:
        anchor = "def _cmd_swarm("
        idx = text.find(anchor)
        if idx == -1:
            raise RuntimeError("Missing _cmd_swarm in src/azmy/cli.py")
        text = text[:idx] + HELPER_CODE + "\n\n" + text[idx:]

    old_call = "            result = sender(goal)"
    if old_call in text:
        text = text.replace(
            old_call, "            result = _invoke_swarm_sender(sender, goal)", 1
        )

    rejected_block = (
        "            if rejected_exc and isinstance(exc, rejected_exc):\n"
        '                print(f"Error: result rejected by bus: {exc}", file=sys.stderr)\n'
        "                return 1\n"
    )
    if "isinstance(exc, KeyError)" not in text:
        if rejected_block not in text:
            raise RuntimeError("Missing rejected_exc block in src/azmy/cli.py")
        text = text.replace(rejected_block, rejected_block + KEYERROR_SNIPPET, 1)

    ast.parse(text, filename=str(path))
    if text != original:
        path.write_text(text, encoding="utf-8")
        return True
    return False


def patch_tests(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    if TEST_NAME in text:
        return False
    updated = text + TEST_CODE
    ast.parse(updated, filename=str(path))
    path.write_text(updated, encoding="utf-8")
    return True


def main() -> int:
    cli_changed = patch_cli(CLI_PATH)
    test_changed = patch_tests(TEST_PATH)
    print(f"patched: cli={cli_changed}, tests={test_changed}")

    subprocess.run(["black", str(CLI_PATH), str(TEST_PATH)], check=True)
    subprocess.run(["black", "--check", str(CLI_PATH), str(TEST_PATH)], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
