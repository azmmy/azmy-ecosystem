"""Integration test for llm_integration through real backbone.

Uses fake api_endpoint (127.0.0.1:1) — HTTP fails fast (connection
refused), no internet needed, no API key needed.
"""

from __future__ import annotations

import pytest

from azmy.llm_integration import LLMIntegrationAdapter, LLMRequest


def test_adapter_query_against_real_backbone_http_fails_fast():
    """Real backbone: fake endpoint → HTTP fails fast → None → ok=False."""
    adapter = LLMIntegrationAdapter(
        api_endpoint="http://127.0.0.1:1",
        api_key="fake-key",
    )
    adapter._lazy_load()
    if not adapter.backbone_linked:
        pytest.skip(f"backbone not linked: {adapter._load_error}")

    r = adapter.query(LLMRequest(task_description="hello"))
    assert r.ok is False
    assert r.text is None
    assert r.error is not None
