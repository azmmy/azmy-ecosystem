from azmy.bridge.backbone_adapter import FallbackBridge, load_backbone_bridge


def test_fallback_bridge_contract(monkeypatch) -> None:
    monkeypatch.delenv("BACKBONE_PROJECTS_DIR", raising=False)
    monkeypatch.delenv("BACKBONE_VAULT_DIR", raising=False)

    bridge = FallbackBridge()
    st = bridge.status()
    assert st.available is False
    assert st.mode == "fallback"

    res = bridge.run_contract({"id": "smoke-1"})
    assert res["ok"] is True
    assert res["contract_id"] == "smoke-1"


def test_loader_returns_bridge_instance() -> None:
    bridge = load_backbone_bridge()
    st = bridge.status()
    assert st.mode in {"backbone_local", "backbone_cli", "fallback"}
