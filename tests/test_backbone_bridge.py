from azmy.bridge.backbone_adapter import FallbackBridge, load_backbone_bridge


def test_fallback_bridge_contract(monkeypatch) -> None:
    monkeypatch.delenv("BACKBONE_PROJECTS_DIR", raising=False)
    monkeypatch.delenv("BACKBONE_VAULT_DIR", raising=False)

    bridge = FallbackBridge()
    st = bridge.status()
    assert st.available is False
    assert st.mode == "fallback"

    res = bridge.run_contract({"id": "smoke-1"})
    assert res["ok"] is False
    assert res["mode"] == "fallback"
    assert res["contract_id"] == "smoke-1"
    assert "error" in res and isinstance(res["error"], str) and res["error"]
    assert res.get("output") is None


def test_loader_returns_bridge_instance() -> None:
    bridge = load_backbone_bridge()
    st = bridge.status()
    assert st.mode in {"backbone_local", "backbone_cli", "fallback"}


def test_cli_bridge_status_json(monkeypatch, capsys) -> None:
    import json
    import sys
    from azmy import cli

    monkeypatch.setattr(sys, "argv", ["azmy", "--bridge-status", "--json"])
    try:
        cli.main()
    except SystemExit as exc:
        assert exc.code == 0

    out = capsys.readouterr().out
    data = json.loads(out)
    assert data["mode"] in {"backbone_local", "backbone_cli", "fallback"}
    assert "available" in data


def test_cli_bridge_status_and_unsupported_action(monkeypatch) -> None:
    import subprocess
    from azmy.bridge.backbone_adapter import CliBackboneBridge

    bridge = CliBackboneBridge("/usr/bin/backbone", "/tmp/proj", "/tmp/vault")
    st = bridge.status()
    assert st.available is True
    assert st.mode == "backbone_cli"
    assert st.projects_dir == "/tmp/proj"
    assert st.vault_dir == "/tmp/vault"

    bad = bridge.run_contract({"id": "c-bad", "action": "deploy"})
    assert bad["ok"] is False
    assert bad["mode"] == "backbone_cli"
    assert "unsupported action: deploy" in bad["error"]

    calls: list[list[str]] = []

    def fake_run(cmd, capture_output, text, timeout, check):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, stdout=" ok \n", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    ok = bridge.run_contract({"id": "c-ok", "action": "selfcheck"})
    assert ok["ok"] is True
    assert ok["returncode"] == 0
    assert ok["stdout"] == "ok"
    assert calls == [["/usr/bin/backbone", "selfcheck"]]


def test_loader_uses_backbone_agents_factory(monkeypatch) -> None:
    # disable symlink/env detection so we can test the factory path
    monkeypatch.setattr(
        "azmy.bridge.capabilities._detect_root", lambda: (None, "none")
    )
    import importlib
    import types
    from azmy.bridge import backbone_adapter
    from azmy.bridge.contracts import BridgeStatus

    class FakeBridge:
        def status(self) -> BridgeStatus:
            return BridgeStatus(
                available=True,
                mode="backbone_local",
                projects_dir="/p",
                vault_dir="/v",
                reason=None,
            )

        def run_contract(self, contract: dict) -> dict:
            return {"ok": True, "mode": "backbone_local", "contract_id": contract["id"]}

    captured: dict[str, str | None] = {}

    def create_bridge(projects_dir: str | None, vault_dir: str | None) -> FakeBridge:
        captured["projects_dir"] = projects_dir
        captured["vault_dir"] = vault_dir
        return FakeBridge()

    mod = types.ModuleType("backbone_agents.bridge")
    mod.create_bridge = create_bridge  # type: ignore[attr-defined]

    monkeypatch.setenv("BACKBONE_PROJECTS_DIR", "/p")
    monkeypatch.setenv("BACKBONE_VAULT_DIR", "/v")
    orig_import = importlib.import_module

    def fake_import(name: str):
        if name == "backbone_agents.bridge":
            return mod
        return orig_import(name)

    monkeypatch.setattr(importlib, "import_module", fake_import)

    bridge = backbone_adapter.load_backbone_bridge()
    st = bridge.status()
    assert st.mode == "backbone_local"
    assert captured == {"projects_dir": "/p", "vault_dir": "/v"}


def test_loader_fallback_when_no_module_and_no_cli(monkeypatch) -> None:
    monkeypatch.setattr(
        "azmy.bridge.capabilities._detect_root", lambda: (None, "none")
    )
    import importlib
    import shutil
    from azmy.bridge.backbone_adapter import FallbackBridge, load_backbone_bridge

    orig_import = importlib.import_module

    def raise_missing(name: str):
        if name == "backbone_agents.bridge":
            raise ModuleNotFoundError(name)
        return orig_import(name)

    monkeypatch.setattr(importlib, "import_module", raise_missing)
    monkeypatch.setattr(shutil, "which", lambda cmd: None)

    bridge = load_backbone_bridge()
    assert isinstance(bridge, FallbackBridge)
    st = bridge.status()
    assert st.available is False
    assert st.mode == "fallback"
    assert "neither backbone package nor CLI available" in (
        st.reason or ""
    )
