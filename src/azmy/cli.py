"""أداة سطر الأوامر — الإصدار ديناميكي + حالة التكامل الكاملة."""

import sys
import argparse
from azmy import __version__, BACKBONE_AVAILABLE


def show_status():
    """عرض حالة التكامل الكاملة — بطاقة تعريف المشروع."""
    print("=" * 58)
    print(f"🚀 AZMY Ecosystem v{__version__}")
    print(f"🦴 Backbone linked: {BACKBONE_AVAILABLE}")
    print("=" * 58)

    # 1. النوى الخمس العربية
    print("\n🧠 النوى العربية (5):")
    cores = []
    for name, mod in [
        ("BrainCore", "brain"),
        ("VisionCore", "vision"),
        ("CodeCore", "code"),
        ("AuditCore", "audit"),
        ("DomainCore", "domain"),
    ]:
        try:
            m = __import__(f"azmy.cores.{mod}", fromlist=[name])
            cls = getattr(m, name)
            inst = cls()
            if hasattr(inst, "_lazy_load"):
                inst._lazy_load()
            # فحص جميع السمات المحتملة
            linked = (
                getattr(inst, "_kernel", None)
                or getattr(inst, "_gateway", None)
                or getattr(inst, "_generator", None)
                or getattr(inst, "_logger", None)
                or getattr(inst, "_domain", None)
                or getattr(inst, "_dispatcher", None)
            )
            icon = "✅" if linked else "⚠️"
            print(f"   {icon} {name}")
            cores.append(bool(linked))
        except Exception as e:
            print(f"   ❌ {name}: {e}")

    # 2. الوكلاء الحقيقيون من Backbone
    print("\n🤖 الوكلاء الحقيقيون من Backbone (5):")
    agents = []
    agent_list = [
        ("VisionAgent", "vision_agent_adapter", "VisionAgentAdapter"),
        ("CodeAgent", "code_agent_adapter", "CodeAgentAdapter"),
        (
            "AuditReleaseAgent",
            "audit_release_agent_adapter",
            "AuditReleaseAgentAdapter",
        ),
        ("HealthMonitorAgent", "health_monitor_adapter", "HealthMonitorAdapter"),
        ("AgentContract", "agent_contract_adapter", "AgentContractAdapter"),
    ]
    for display_name, mod, cls in agent_list:
        try:
            m = __import__(f"azmy.adapters.{mod}", fromlist=[cls])
            inst = getattr(m, cls)()
            if hasattr(inst, "_lazy_load"):
                inst._lazy_load()
            linked = (
                getattr(inst, "_agent", None) is not None
                or getattr(inst, "_contract", None) is not None
            )
            icon = "✅" if linked else "⚠️"
            print(f"   {icon} {display_name}")
            agents.append(bool(linked))
        except Exception as e:
            print(f"   ❌ {display_name}: {e}")

    # 3. المترجمات المدعومة
    print("\n🔌 المترجمات المدعومة:")
    try:
        from azmy import backbone_real

        compilers = [
            f.name.replace(".py", "")
            for f in __import__("pathlib")
            .Path(
                str(__import__("pathlib").Path(backbone_real.__file__).parent)
                + "/compilers"
            )
            .glob("*.py")
            if f.name != "__init__.py"
        ]
        print(f"   📦 {len(compilers)} مترجم: {', '.join(compilers[:6])}...")
    except Exception:
        print("   ⚠️  تعذر قراءة المترجمات")

    # 4. الملخص
    total_cores = sum(cores)
    total_agents = sum(agents)
    print("\n" + "=" * 58)
    print(f"📊 الملخص: {total_cores}/5 نوى | {total_agents}/5 وكلاء")
    print(f"🌐 PyPI: pip install azmy-ecosystem")
    print(f"🏆 GitHub: github.com/azmmy/azmy-ecosystem")
    print("=" * 58)


def show_bridge_status(as_json: bool = False) -> None:
    """عرض حالة الجسر الاختياري مع backbone عبر العقود والبيئة."""
    import json
    from dataclasses import asdict
    from azmy.bridge import load_backbone_bridge

    status = load_backbone_bridge().status()
    payload = asdict(status)
    if as_json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return

    icon = "✅" if status.available else "⚠️"
    print("=" * 58)
    print(f"{icon} Backbone Bridge: {status.mode}")
    print(f"   available   : {status.available}")
    print(f"   projects_dir: {status.projects_dir or '-'}")
    print(f"   vault_dir   : {status.vault_dir or '-'}")
    if status.reason:
        print(f"   reason      : {status.reason}")
    print("=" * 58)


def main():
    parser = argparse.ArgumentParser(description="AZMY Ecosystem CLI")
    parser.add_argument("--version", "-v", action="store_true", help="عرض الإصدار")
    parser.add_argument("--test", "-t", action="store_true", help="اختبار سريع")
    parser.add_argument(
        "--status", "-s", action="store_true", help="حالة التكامل الكاملة"
    )
    parser.add_argument(
        "--bridge-status", action="store_true", help="فحص حالة جسر backbone"
    )
    parser.add_argument(
        "--json", action="store_true", help="إخراج JSON مع --bridge-status"
    )
    args = parser.parse_args()

    if args.version:
        print(f"🚀 AZMY Ecosystem v{__version__}")
        print(f"🦴 Backbone linked: {BACKBONE_AVAILABLE}")
        sys.exit(0)

    if args.status:
        show_status()
        sys.exit(0)

    if args.bridge_status:
        show_bridge_status(as_json=args.json)
        sys.exit(0)

    if args.test:
        print("🧪 جاري تشغيل اختبار سريع...")
        from azmy.adapters.content_creator import VideoScriptStudioAgent

        agent = VideoScriptStudioAgent()
        result = agent.process(topic="اختبار CLI", duration="30s")
        print(f"✅ نجح الاختبار: {result.metadata['topic']}")
        sys.exit(0)

    parser.print_help()


if __name__ == "__main__":
    main()
