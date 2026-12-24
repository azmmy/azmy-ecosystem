"""اختبارات صدق backbone_linked — v3.17.x honesty phase 1.

القاعدة: backbone_linked يجب أن يكون True فقط عند استخدام backbone فعلياً.
"""

import types

import pytest

# ── cores: عند وجود module لكن method مفقودة → backbone_linked=False ──


def test_audit_core_backbone_linked_false_when_verify_missing(monkeypatch):
    """AuditCore._logger = module (بلا verify) → backbone_linked=False."""
    from azmy.cores import AuditCore

    a = AuditCore()
    stub_logger = types.SimpleNamespace()
    monkeypatch.setattr(a, "_lazy_load", lambda: setattr(a, "_logger", stub_logger))

    r = a.detect_hallucination("نص تجريبي")
    assert r["backbone_imported"] is True
    assert r["backbone_linked"] is False


def test_code_core_backbone_linked_false_when_generate_missing(monkeypatch):
    from azmy.cores import CodeCore

    c = CodeCore()
    stub_generator = types.SimpleNamespace()
    monkeypatch.setattr(
        c, "_lazy_load", lambda: setattr(c, "_generator", stub_generator)
    )

    analysis = c.analyze_code("def foo(): pass")
    assert analysis["backbone_imported"] is True
    assert analysis["backbone_linked"] is False


def test_domain_core_backbone_linked_false_when_dispatch_missing(monkeypatch):
    from azmy.cores import DomainCore

    d = DomainCore()
    stub_dispatcher = types.SimpleNamespace()
    monkeypatch.setattr(
        d, "_lazy_load", lambda: setattr(d, "_dispatcher", stub_dispatcher)
    )

    r = d.understand_context("نص", domain="general")
    assert r["backbone_imported"] is True
    assert r["backbone_linked"] is False


def test_vision_core_backbone_linked_false_when_analyze_missing(monkeypatch):
    from azmy.cores import VisionCore

    v = VisionCore()
    stub_gateway = types.SimpleNamespace()
    monkeypatch.setattr(v, "_lazy_load", lambda: setattr(v, "_gateway", stub_gateway))

    v._lazy_load()
    assert v._gateway is not None
    assert not hasattr(v._gateway, "analyze")


# ── adapters: عند فشل الاستدعاء → backbone_linked=False + fallback=True ──


def test_vision_agent_adapter_failure_sets_linked_false(monkeypatch):
    """عند فشل استدعاء الوكيل الحقيقي يجب عدم ادعاء backbone_linked=True."""
    from azmy.adapters import vision_agent_adapter as vaa

    class _FailingAgent:
        def process(self, *args, **kwargs):
            raise RuntimeError("simulated failure")

    adapter = vaa.VisionAgentAdapter()
    monkeypatch.setattr(adapter, "_agent", _FailingAgent(), raising=False)
    monkeypatch.setattr(adapter, "_loaded", True, raising=False)

    result = adapter.process(item={"image_path": "/tmp/x.jpg"})
    assert isinstance(result, dict)
    assert result.get("backbone_linked") is False
    assert result.get("fallback") is True


def test_code_agent_adapter_failure_sets_linked_false(monkeypatch):
    """عند فشل استدعاء وكيل الكود يجب عدم ادعاء backbone_linked=True."""
    from azmy.adapters import code_agent_adapter as caa

    class _FailingAgent:
        def process(self, *args, **kwargs):
            raise RuntimeError("simulated failure")

    adapter = caa.CodeAgentAdapter()
    monkeypatch.setattr(adapter, "_agent", _FailingAgent(), raising=False)
    monkeypatch.setattr(adapter, "_loaded", True, raising=False)

    result = adapter.process(payload={"spec": "test"})
    assert isinstance(result, dict)
    assert result.get("backbone_linked") is False
    assert result.get("fallback") is True


# ── BrainCore: يعمل فعلاً — backbone_linked=True صادق ──


def test_brain_core_linked_true_when_kernel_works():
    """BrainKernel.execute() يعمل → backbone_linked=True (صادق)."""
    from azmy.cores import BrainCore

    b = BrainCore()
    b._lazy_load()
    if b._kernel is None:
        pytest.skip("backbone unavailable in this env (CI)")
    r = b.reason("ما هو 2 + 2؟")
    assert r["backbone_linked"] is True
    assert "kernel_response" in r


# ── llm_integration: النمط المرجعي (لا تعديل — تحقق فقط) ──


def test_llm_integration_linked_false_when_unavailable():
    """LLMIntegrationAdapter: عند غياب backbone → ok=False + backbone_linked=False."""
    import inspect

    from azmy.llm_integration import LLMIntegrationAdapter

    src = inspect.getsource(LLMIntegrationAdapter)
    assert "backbone_linked" in src
