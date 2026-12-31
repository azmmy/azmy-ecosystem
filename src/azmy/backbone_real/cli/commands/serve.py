"""أمر موحد يشغّل كل الخدمات في عملية واحدة (process-local memory shared)."""
from __future__ import annotations
import time
from pathlib import Path


def cmd_serve(port: int = 8080, api_port: int = 8000, host: str = "0.0.0.0") -> int:
    try:
        from backbone_agents.observability.dashboard import DashboardServer
        from backbone_agents.api.gateway import APIGateway
        from backbone_agents.api.auth import get_token_store
        from backbone_agents.plugins import build_five_kernels_registry, AddonManifest, KernelCapability

        registry = build_five_kernels_registry()

        dash = DashboardServer(host=host, port=port)
        dash.start(blocking=False)

        # حقن registry في الـ gateway (نفس الذاكرة)
        api = APIGateway(host=host, port=api_port, registry=registry)
        api.start(blocking=False)

        token = get_token_store().create_token("serve-demo", ["read", "execute"])
        # كتابة token في ملف يقرأه bba run
        Path("serve.token").write_text(token, encoding="utf-8")

        print("=" * 60)
        print("🦴 Backbone Agents — Unified Server")
        print("=" * 60)
        print(f"🖥️  Dashboard:  http://127.0.0.1:{port}")
        print(f"🚀 API:        http://127.0.0.1:{api_port}")
        print(f"🔑 Token:      {token}")
        print(f"🧩 Kernels:    {len(registry._verifier._policies)} active")
        print("=" * 60)
        print("✅ كل الخدمات في عملية واحدة — الذاكرة مشتركة")
        print("💡 bba run <Agent> الآن يعمل عبر POST للـ API")
        print("💡 اضغط Ctrl+C للإيقاف")
        print()

        m = AddonManifest(addon_id="demo-agent", kernel_id="kernel.runtime",
                          requested_capabilities=frozenset({KernelCapability.READ_CONTEXT}))
        registry.register(m, lambda ctx, p: {"ok": True})
        for i in range(5):
            registry.execute("kernel.runtime", "demo-agent", {"i": i})
        print("📊 5 demo tasks recorded — ستظهر في Dashboard")

        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n⏹️  Server stopped.")
        return 0
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1
