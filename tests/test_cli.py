"""اختبارات CLI الموحّد (v3.16.0) — argparse subparsers + legacy flags."""

import json
import sys

import pytest

from azmy import __version__
from azmy import cli


def _run(monkeypatch, *argv):
    monkeypatch.setattr(sys, "argv", ["azmy", *argv])
    with pytest.raises(SystemExit) as exc:
        cli.main()
    return exc.value.code


# ── legacy flags ──


def test_legacy_version_flag(monkeypatch, capsys):
    assert _run(monkeypatch, "--version") == 0
    out = capsys.readouterr().out
    assert __version__ in out
    assert "Backbone linked:" in out


def test_legacy_bridge_status_json(monkeypatch, capsys):
    assert _run(monkeypatch, "--bridge-status", "--json") == 0
    data = json.loads(capsys.readouterr().out)
    assert "available" in data and "mode" in data


# ── subcommand: version ──


def test_version_subcommand(monkeypatch, capsys):
    assert _run(monkeypatch, "version") == 0
    assert __version__ in capsys.readouterr().out


# ── subcommand: capabilities ──


def test_capabilities_subcommand(monkeypatch, capsys):
    assert _run(monkeypatch, "capabilities") == 0
    data = json.loads(capsys.readouterr().out)
    assert "found" in data and "modules" in data and "wrapped_modules" in data


def test_capabilities_subcommand_with_mock(monkeypatch, capsys):
    from dataclasses import dataclass, field
    from azmy.bridge import capabilities as capmod

    @dataclass
    class _StubCaps:
        found: bool = False
        modules: list = field(default_factory=list)

    monkeypatch.setattr(capmod, "detect_capabilities", lambda: _StubCaps())
    assert _run(monkeypatch, "capabilities") == 0
    assert json.loads(capsys.readouterr().out) == {"found": False, "modules": []}


# ── subcommand: delegate ──


def test_delegate_subcommand_mocked(monkeypatch, capsys):
    from azmy.delegation import DelegationResult, DelegationTask

    class _StubDeleg:
        def create_task(self, description, capabilities):
            return DelegationTask(
                task_id="t-1",
                description=description,
                required_capabilities=tuple(capabilities),
            )

        def delegate(self, task_id):
            return DelegationResult(
                task_id=task_id, agent_id="agent-x", ok=True, error=None
            )

    monkeypatch.setattr("azmy.delegation.LocalTaskDelegation", _StubDeleg)
    code = _run(monkeypatch, "delegate", "--goal", "test", "--capabilities", "a,b")
    assert code == 0
    out = capsys.readouterr().out
    assert "task_id=t-1" in out and "agent_id=agent-x" in out and "ok=True" in out


def test_delegate_subcommand_failure(monkeypatch, capsys):
    from azmy.delegation import DelegationResult, DelegationTask

    class _StubDeleg:
        def create_task(self, description, capabilities):
            return DelegationTask(
                task_id="t-2",
                description=description,
                required_capabilities=tuple(capabilities),
            )

        def delegate(self, task_id):
            return DelegationResult(
                task_id=task_id, agent_id=None, ok=False, error="no capable agent"
            )

    monkeypatch.setattr("azmy.delegation.LocalTaskDelegation", _StubDeleg)
    assert _run(monkeypatch, "delegate", "--goal", "x") == 1
    out = capsys.readouterr().out
    assert "ok=False" in out and "no capable agent" in out


# ── subcommand: llm query ──


def test_llm_query_missing_key(monkeypatch, capsys):
    monkeypatch.delenv("AZMY_LLM_API_KEY", raising=False)
    code = _run(
        monkeypatch,
        "llm",
        "query",
        "--endpoint",
        "https://example.invalid",
        "--task",
        "hi",
    )
    assert code == 2
    assert "missing API key" in capsys.readouterr().err


def test_llm_query_success(monkeypatch, capsys):
    from azmy.llm_integration import LLMResponse

    class _StubAdapter:
        def __init__(self, api_endpoint, api_key, max_requests_per_minute=10):
            pass

        def query(self, request):
            return LLMResponse(ok=True, text="hello", error=None)

    monkeypatch.setattr("azmy.llm_integration.LLMIntegrationAdapter", _StubAdapter)
    code = _run(
        monkeypatch,
        "llm",
        "query",
        "--endpoint",
        "https://x.invalid",
        "--task",
        "greet",
        "--api-key",
        "test-key",
    )
    assert code == 0
    assert capsys.readouterr().out.strip() == "hello"


def test_llm_query_failure(monkeypatch, capsys):
    from azmy.llm_integration import LLMResponse

    class _StubAdapter:
        def __init__(self, api_endpoint, api_key, max_requests_per_minute=10):
            pass

        def query(self, request):
            return LLMResponse(ok=False, text=None, error="rate limited")

    monkeypatch.setattr("azmy.llm_integration.LLMIntegrationAdapter", _StubAdapter)
    code = _run(
        monkeypatch,
        "llm",
        "query",
        "--endpoint",
        "https://x.invalid",
        "--task",
        "t",
        "--api-key",
        "k",
    )
    assert code == 1
    assert "rate limited" in capsys.readouterr().err


def test_llm_bare_prints_help(monkeypatch, capsys):
    assert _run(monkeypatch, "llm") == 2
    assert "query" in capsys.readouterr().out


# ── subcommand: orchestrate ──


def test_orchestrate_unknown_compiler(monkeypatch, capsys):
    """مع REGISTRY وهمي — يعمل في CI بلا backbone_real."""
    import sys as _sys
    import types as _types

    fake_backbone = _types.ModuleType("azmy.backbone_real")
    fake_compilers = _types.ModuleType("azmy.backbone_real.compilers")
    fake_compilers.REGISTRY = {"langgraph": object(), "crewai": object()}
    fake_backbone.compilers = fake_compilers
    monkeypatch.setitem(_sys.modules, "azmy.backbone_real", fake_backbone)
    monkeypatch.setitem(_sys.modules, "azmy.backbone_real.compilers", fake_compilers)

    code = _run(monkeypatch, "orchestrate", "--goal", "x", "--compiler", "nope")
    assert code == 2
    err = capsys.readouterr().err
    assert "unknown compiler" in err
    assert "langgraph" in err


def test_orchestrate_success(monkeypatch, capsys):
    from azmy.orchestrator.orchestrator import OrchestratorResult

    class _StubOrch:
        def __init__(
            self,
            provider="gemini",
            api_key=None,
            workflow_adapter=None,
            kernels_adapter=None,
        ):
            pass

        def process(self, goal, compiler="langgraph", output_dir=None, **kwargs):
            return OrchestratorResult(
                success=True,
                output="result-text",
                latency_ms=42,
                agents=["agent-a", "agent-b"],
                compiler_used=compiler,
            )

    monkeypatch.setattr("azmy.orchestrator.Orchestrator", _StubOrch)
    code = _run(monkeypatch, "orchestrate", "--goal", "build", "--compiler", "crewai")
    assert code == 0
    out = capsys.readouterr().out
    assert "success=True" in out and "compiler=crewai" in out and "result-text" in out


def test_orchestrate_failure(monkeypatch, capsys):
    from azmy.orchestrator.orchestrator import OrchestratorResult

    class _StubOrch:
        def __init__(self, *a, **kw):
            pass

        def process(self, goal, compiler="langgraph", output_dir=None, **kwargs):
            return OrchestratorResult(
                success=False,
                output=None,
                latency_ms=5,
                agents=[],
                compiler_used=compiler,
                validation_report={"err": "bad"},
            )

    monkeypatch.setattr("azmy.orchestrator.Orchestrator", _StubOrch)
    assert _run(monkeypatch, "orchestrate", "--goal", "x") == 1
    assert "success=False" in capsys.readouterr().out


def test_compile_unknown_compiler(monkeypatch, capsys):
    import sys
    import types
    from azmy import cli

    pkg = types.ModuleType("azmy.backbone_real")
    comp_mod = types.ModuleType("azmy.backbone_real.compilers")

    class Dummy:
        supported_patterns = ("router",)

        def compile(self, contract, output_dir):
            return [f"{output_dir}/out.py"]

    comp_mod.REGISTRY = {"langgraph": Dummy()}
    monkeypatch.setitem(sys.modules, "azmy.backbone_real", pkg)
    monkeypatch.setitem(sys.modules, "azmy.backbone_real.compilers", comp_mod)

    rc = cli._cmd_compile("unknown", "router", "./out")
    err = capsys.readouterr().err
    assert rc == 2
    assert "unknown compiler" in err


def test_compile_empty_supported_patterns(monkeypatch, capsys):
    import sys
    import types
    from azmy import cli

    pkg = types.ModuleType("azmy.backbone_real")
    comp_mod = types.ModuleType("azmy.backbone_real.compilers")

    class EmptyComp:
        supported_patterns = ()

        def compile(self, contract, output_dir):
            raise AssertionError("should not compile")

    comp_mod.REGISTRY = {"crewai": EmptyComp()}
    monkeypatch.setitem(sys.modules, "azmy.backbone_real", pkg)
    monkeypatch.setitem(sys.modules, "azmy.backbone_real.compilers", comp_mod)

    rc = cli._cmd_compile("crewai", "router", "./out")
    assert rc == 2


def test_compile_calls_positional_two_args(monkeypatch, tmp_path, capsys):
    import sys
    import types
    from azmy import cli

    calls = []
    pkg = types.ModuleType("azmy.backbone_real")
    comp_mod = types.ModuleType("azmy.backbone_real.compilers")

    class FakeComp:
        supported_patterns = ("router", "sequential")

        def compile(self, contract, output_dir):
            calls.append((contract, output_dir))
            return [f"{output_dir}/generated_graph.py"]

    comp_mod.REGISTRY = {"langgraph": FakeComp()}
    monkeypatch.setitem(sys.modules, "azmy.backbone_real", pkg)
    monkeypatch.setitem(sys.modules, "azmy.backbone_real.compilers", comp_mod)

    out_dir = tmp_path / "gen"
    rc = cli._cmd_compile(
        "langgraph", "router", str(out_dir), source="demo", name="proj"
    )
    out = capsys.readouterr().out
    assert rc == 0
    assert len(calls) == 1
    contract, passed_dir = calls[0]
    assert passed_dir == str(out_dir)
    assert contract["project_metadata"]["name"] == "proj"
    assert contract["project_metadata"]["selected_pattern"] == "router"
    assert "generated_graph.py" in out


def test_compile_missing_backbone_real(monkeypatch, capsys):
    import builtins
    from azmy import cli

    real_import = builtins.__import__

    def fake_import(name, *args, **kwargs):
        if name == "azmy.backbone_real.compilers":
            raise ModuleNotFoundError(name)
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    rc = cli._cmd_compile("langgraph", "router", "./out")
    assert rc == 1
    assert "not available" in capsys.readouterr().err


def test_swarm_missing_secret(monkeypatch, capsys):
    from azmy import cli

    monkeypatch.delenv("AZMY_SWARM_BUS_SECRET", raising=False)
    rc = cli._cmd_swarm("status")
    assert rc == 2
    assert "AZMY_SWARM_BUS_SECRET" in capsys.readouterr().err


def test_swarm_invalid_base64_secret(monkeypatch, capsys):
    from azmy import cli

    monkeypatch.setenv("AZMY_SWARM_BUS_SECRET", "not-valid-base64!!!")
    rc = cli._cmd_swarm("status")
    assert rc == 2
    assert "invalid base64" in capsys.readouterr().err


def test_swarm_missing_bus_module(monkeypatch, capsys):
    import base64
    from azmy import cli

    monkeypatch.setenv(
        "AZMY_SWARM_BUS_SECRET",
        base64.b64encode(b"secret-bytes").decode("ascii"),
    )
    rc = cli._cmd_swarm("status", bus_module="azmy.backbone_real.missing_bus")
    assert rc == 1
    assert "not available" in capsys.readouterr().err


def test_swarm_dispatch_uses_message_bus(monkeypatch, capsys):
    import base64
    import sys
    import types
    from azmy import cli

    raw = b"azmy-swarm-secret-key"
    monkeypatch.setenv("AZMY_SWARM_BUS_SECRET", base64.b64encode(raw).decode("ascii"))
    seen = []

    class FakeMessageBus:
        def dispatch(self, goal):
            seen.append(("dispatch", goal))
            return {"ok": True}

    mod = types.ModuleType("azmy.backbone_real.multi_agent.bus")
    mod.MessageBus = FakeMessageBus
    monkeypatch.setitem(sys.modules, "azmy.backbone_real.multi_agent.bus", mod)

    rc = cli._cmd_swarm(
        "dispatch",
        goal="sync-nodes",
        bus_module="azmy.backbone_real.multi_agent.bus",
        as_json=True,
    )
    out = capsys.readouterr().out
    assert rc == 0
    assert seen == [("dispatch", "sync-nodes")]
    assert '"ok": true' in out


def test_swarm_secret_file_and_max_bytes(tmp_path, capsys):
    import base64
    import sys
    import types
    from azmy import cli

    secret_file = tmp_path / "bus.b64"
    secret_file.write_text(
        base64.b64encode(b"file-secret").decode("ascii"), encoding="utf-8"
    )
    seen = []

    class FakeBus:
        def __init__(self, max_bytes=65536):
            self.max_bytes = max_bytes
            self.sanitizer = None

        def dispatch(self, goal):
            seen.append(goal)
            return {"ok": True}

    mod = types.ModuleType("azmy.backbone_real.multi_agent.bus")
    mod.MessageBus = FakeBus
    old = sys.modules.get("azmy.backbone_real.multi_agent.bus")
    sys.modules["azmy.backbone_real.multi_agent.bus"] = mod
    try:
        rc = cli._cmd_swarm(
            "dispatch",
            goal="ping",
            bus_module="azmy.backbone_real.multi_agent.bus",
            secret_file=str(secret_file),
            max_bytes=128,
            as_json=True,
        )
    finally:
        if old is None:
            sys.modules.pop("azmy.backbone_real.multi_agent.bus", None)
        else:
            sys.modules["azmy.backbone_real.multi_agent.bus"] = old

    out = capsys.readouterr().out
    assert rc == 0
    assert seen == ["ping"]
    assert '"ok": true' in out


def test_swarm_dispatch_exceeds_max_bytes_returns_2(monkeypatch, capsys):
    import base64
    import sys
    import types
    from azmy import cli

    monkeypatch.setenv(
        "AZMY_SWARM_BUS_SECRET",
        base64.b64encode(b"env-secret").decode("ascii"),
    )
    seen = []

    class FakeBus:
        def __init__(self, max_bytes=65536):
            self.max_bytes = max_bytes
            self.sanitizer = None

        def dispatch(self, goal):
            seen.append(goal)
            return {"ok": True}

    mod = types.ModuleType("azmy.backbone_real.multi_agent.bus")
    mod.MessageBus = FakeBus
    old = sys.modules.get("azmy.backbone_real.multi_agent.bus")
    sys.modules["azmy.backbone_real.multi_agent.bus"] = mod
    try:
        rc = cli._cmd_swarm(
            "dispatch",
            goal="payload-longer-than-limit",
            bus_module="azmy.backbone_real.multi_agent.bus",
            max_bytes=8,
            as_json=True,
        )
    finally:
        if old is None:
            sys.modules.pop("azmy.backbone_real.multi_agent.bus", None)
        else:
            sys.modules["azmy.backbone_real.multi_agent.bus"] = old

    captured = capsys.readouterr()
    assert rc == 2
    assert seen == []
    assert "exceeds bus max_bytes" in captured.err


def test_swarm_dispatch_message_too_large_returns_2(monkeypatch, capsys):
    import base64
    import sys
    import types
    from azmy import cli

    monkeypatch.setenv(
        "AZMY_SWARM_BUS_SECRET",
        base64.b64encode(b"env-secret").decode("ascii"),
    )

    class MessageTooLarge(Exception):
        pass

    class FakeBus:
        def __init__(self, max_bytes=65536):
            self.max_bytes = max_bytes
            self.sanitizer = None

        def dispatch(self, goal):
            raise MessageTooLarge(f"oversized goal: {goal}")

    mod = types.ModuleType("azmy.backbone_real.multi_agent.bus")
    mod.MessageBus = FakeBus
    mod.MessageTooLarge = MessageTooLarge
    old = sys.modules.get("azmy.backbone_real.multi_agent.bus")
    sys.modules["azmy.backbone_real.multi_agent.bus"] = mod
    try:
        rc = cli._cmd_swarm(
            "dispatch",
            goal="compact-goal",
            bus_module="azmy.backbone_real.multi_agent.bus",
            max_bytes=1024,
            as_json=True,
        )
    finally:
        if old is None:
            sys.modules.pop("azmy.backbone_real.multi_agent.bus", None)
        else:
            sys.modules["azmy.backbone_real.multi_agent.bus"] = old

    captured = capsys.readouterr()
    assert rc == 2
    assert "message too large" in captured.err


def test_swarm_dispatch_result_rejected_returns_1(monkeypatch, capsys):
    import base64
    import sys
    import types
    from azmy import cli

    monkeypatch.setenv(
        "AZMY_SWARM_BUS_SECRET",
        base64.b64encode(b"env-secret").decode("ascii"),
    )

    class ResultRejected(Exception):
        pass

    class FakeBus:
        def __init__(self, max_bytes=65536):
            self.max_bytes = max_bytes
            self.sanitizer = None

        def dispatch(self, goal):
            raise ResultRejected(f"rejected goal: {goal}")

    mod = types.ModuleType("azmy.backbone_real.multi_agent.bus")
    mod.MessageBus = FakeBus
    mod.ResultRejected = ResultRejected
    old = sys.modules.get("azmy.backbone_real.multi_agent.bus")
    sys.modules["azmy.backbone_real.multi_agent.bus"] = mod
    try:
        rc = cli._cmd_swarm(
            "dispatch",
            goal="compact-goal",
            bus_module="azmy.backbone_real.multi_agent.bus",
            max_bytes=1024,
            as_json=True,
        )
    finally:
        if old is None:
            sys.modules.pop("azmy.backbone_real.multi_agent.bus", None)
        else:
            sys.modules["azmy.backbone_real.multi_agent.bus"] = old

    captured = capsys.readouterr()
    assert rc == 1
    assert "result rejected by bus" in captured.err


def test_swarm_secret_file_missing_or_oversized_returns_2(tmp_path, capsys):
    from azmy import cli

    missing_file = tmp_path / "missing.b64"
    rc_missing = cli._cmd_swarm(
        "status",
        bus_module="azmy.backbone_real.multi_agent.bus",
        secret_file=str(missing_file),
        as_json=True,
    )
    err_missing = capsys.readouterr().err
    assert rc_missing == 2
    assert "does not exist or is not a regular file" in err_missing

    oversized_file = tmp_path / "oversized.b64"
    oversized_file.write_bytes(b"A" * 4097)
    rc_oversized = cli._cmd_swarm(
        "status",
        bus_module="azmy.backbone_real.multi_agent.bus",
        secret_file=str(oversized_file),
        as_json=True,
    )
    err_oversized = capsys.readouterr().err
    assert rc_oversized == 2
    assert "size is out of bounds" in err_oversized


def test_swarm_secret_file_invalid_base64_returns_2(tmp_path, capsys):
    from azmy import cli

    invalid_file = tmp_path / "invalid.b64"
    invalid_file.write_text("not-valid-base64!!!", encoding="utf-8")
    rc = cli._cmd_swarm(
        "status",
        bus_module="azmy.backbone_real.multi_agent.bus",
        secret_file=str(invalid_file),
        as_json=True,
    )
    err = capsys.readouterr().err
    assert rc == 2
    assert "invalid base64" in err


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
