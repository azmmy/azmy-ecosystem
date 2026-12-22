"""Tests for azmy.llm_integration — unit (mocked at correct boundary)."""

from __future__ import annotations

import pytest

from azmy.llm_integration import LLMIntegrationAdapter, LLMRequest


def test_adapter_requires_api_endpoint_and_key():
    """No zero-arg construction — api_endpoint and api_key are required."""
    with pytest.raises(TypeError):
        LLMIntegrationAdapter()  # type: ignore[call-arg]


def test_adapter_lazy_load_sets_state():
    """_lazy_load sets _loaded; backbone_linked depends on environment."""
    adapter = LLMIntegrationAdapter(api_endpoint="http://127.0.0.1:1", api_key="fake")
    assert adapter._loaded is False
    assert adapter.backbone_linked is False
    adapter._lazy_load()
    assert adapter._loaded is True
    if not adapter.backbone_linked:
        assert adapter._load_error is not None


def test_adapter_query_returns_error_when_backbone_missing():
    """If backbone not linked, query returns ok=False with an error."""
    adapter = LLMIntegrationAdapter(api_endpoint="http://127.0.0.1:1", api_key="fake")
    adapter._loaded = True
    adapter.backbone_linked = False
    adapter._load_error = "ImportError: simulated"
    r = adapter.query(LLMRequest(task_description="hello"))
    assert r.ok is False
    assert r.text is None
    assert "simulated" in (r.error or "")


def test_adapter_query_calls_impl_query_and_returns_text():
    """Mock at LLMOrchestrator.query (not a fabricated generate())."""

    class FakeOrch:
        def __init__(self) -> None:
            self.calls: list[tuple[str, dict]] = []

        def query(self, agent_id: str, prompt_data: dict) -> str:
            self.calls.append((agent_id, prompt_data))
            return f"echo: {prompt_data['task_description']}"

    fake = FakeOrch()
    adapter = LLMIntegrationAdapter(api_endpoint="http://127.0.0.1:1", api_key="fake")
    adapter._loaded = True
    adapter.backbone_linked = True
    adapter._impl = fake
    r = adapter.query(LLMRequest(task_description="hi", agent_id="agent-1"))
    assert r.ok is True
    assert r.text == "echo: hi"
    assert fake.calls == [("agent-1", {"task_description": "hi"})]


def test_adapter_query_returns_error_when_impl_returns_none():
    """Backbone returning None → LLMResponse(ok=False, error=...)."""

    class FakeOrch:
        def query(self, agent_id: str, prompt_data: dict):
            return None

    adapter = LLMIntegrationAdapter(api_endpoint="http://127.0.0.1:1", api_key="fake")
    adapter._loaded = True
    adapter.backbone_linked = True
    adapter._impl = FakeOrch()
    r = adapter.query(LLMRequest(task_description="hello"))
    assert r.ok is False
    assert r.text is None
    assert r.error is not None
    assert "None" in r.error


def test_adapter_query_propagates_exception_as_error():
    """Impl raising → LLMResponse(ok=False, error=...) — never propagates."""

    class FakeOrch:
        def query(self, agent_id: str, prompt_data: dict):
            raise RuntimeError("boom")

    adapter = LLMIntegrationAdapter(api_endpoint="http://127.0.0.1:1", api_key="fake")
    adapter._loaded = True
    adapter.backbone_linked = True
    adapter._impl = FakeOrch()
    r = adapter.query(LLMRequest(task_description="hello"))
    assert r.ok is False
    assert "RuntimeError" in (r.error or "")
    assert "boom" in (r.error or "")


def test_llm_request_to_prompt_data():
    """task_description stays as-is; context_extras get context_ prefix."""
    req = LLMRequest(
        task_description="analyze X",
        context_extras={"user": "alice", "context_trace_id": "abc"},
        agent_id="agent-1",
    )
    pd = req.to_prompt_data()
    assert pd == {
        "task_description": "analyze X",
        "context_user": "alice",
        "context_trace_id": "abc",
    }
