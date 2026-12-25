"""أداة سطر الأوامر — الإصدار ديناميكي + حالة التكامل الكاملة."""

import argparse
import inspect
import os
import sys
from typing import Any

from azmy import BACKBONE_AVAILABLE, __version__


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
        except (
            ImportError,
            AttributeError,
            RuntimeError,
            ValueError,
            KeyError,
            OSError,
        ) as e:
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
        except (
            ImportError,
            AttributeError,
            RuntimeError,
            ValueError,
            KeyError,
            OSError,
        ) as e:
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
    except (
        ImportError,
        AttributeError,
        RuntimeError,
        ValueError,
        KeyError,
        OSError,
    ):
        print("   ⚠️  تعذر قراءة المترجمات")

    # 4. الملخص
    total_cores = sum(cores)
    total_agents = sum(agents)
    print("\n" + "=" * 58)
    print(f"📊 الملخص: {total_cores}/5 نوى | {total_agents}/5 وكلاء")
    print("🌐 PyPI: pip install azmy-ecosystem")
    print("🏆 GitHub: github.com/azmmy/azmy-ecosystem")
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


# ─── subcommands (v3.16.0) ─────────────────────────────────────────────


def _cmd_version() -> int:
    """azmy version — الإصدار + حالة Backbone."""
    print(f"🚀 AZMY Ecosystem v{__version__}")
    print(f"🦴 Backbone linked: {BACKBONE_AVAILABLE}")
    return 0


def _cmd_capabilities() -> int:
    """azmy capabilities — detect_capabilities() JSON."""
    import json
    from dataclasses import asdict

    from azmy.bridge.capabilities import detect_capabilities

    print(json.dumps(asdict(detect_capabilities()), ensure_ascii=False, indent=2))
    return 0


def _cmd_delegate(goal: str, capabilities: str) -> int:
    """azmy delegate --goal X [--capabilities a,b] — create_task + delegate."""
    from azmy.delegation import LocalTaskDelegation

    caps = [c.strip() for c in capabilities.split(",") if c.strip()]
    deleg = LocalTaskDelegation()
    task = deleg.create_task(description=goal, capabilities=caps)
    result = deleg.delegate(task.task_id)
    print(
        f"task_id={result.task_id} agent_id={result.agent_id} "
        f"ok={result.ok} error={result.error}"
    )
    return 0 if result.ok else 1


def _cmd_llm_query(endpoint: str, task: str, api_key: str) -> int:
    """azmy llm query --endpoint E --task T — LLMIntegrationAdapter.query."""
    from azmy.llm_integration import LLMIntegrationAdapter, LLMRequest

    key = api_key or os.environ.get("AZMY_LLM_API_KEY", "")
    if not key:
        print(
            "ERROR: missing API key (use --api-key or AZMY_LLM_API_KEY)",
            file=sys.stderr,
        )
        return 2
    adapter = LLMIntegrationAdapter(api_endpoint=endpoint, api_key=key)
    resp = adapter.query(LLMRequest(task_description=task))
    if resp.ok:
        print(resp.text or "")
        return 0
    print(f"ERROR: {resp.error}", file=sys.stderr)
    return 1


def _cmd_orchestrate(goal: str, compiler: str, provider: str, output_dir) -> int:
    """azmy orchestrate --goal X [--compiler C] [--provider P] [--output-dir D]."""
    from azmy.orchestrator import Orchestrator

    try:
        from azmy.backbone_real.compilers import REGISTRY

        if compiler not in REGISTRY:
            print(
                f"ERROR: unknown compiler '{compiler}'. "
                f"Available: {sorted(REGISTRY.keys())}",
                file=sys.stderr,
            )
            return 2
    except ModuleNotFoundError:
        pass
    api_key = os.environ.get("AZMY_ORCH_API_KEY") or os.environ.get("AZMY_LLM_API_KEY")
    orch = Orchestrator(provider=provider, api_key=api_key)
    result = orch.process(goal=goal, compiler=compiler, output_dir=output_dir)
    print(
        f"success={result.success} compiler={result.compiler_used} "
        f"latency_ms={result.latency_ms} agents={result.agents}"
    )
    if result.output:
        print(result.output)
    return 0 if result.success else 1


def _cmd_compile(
    compiler_name: str,
    pattern: str,
    output_dir: str,
    contract_json: str | None = None,
    source: str | None = None,
    name: str = "azmy_compile",
) -> int:
    """azmy compile --compiler C [--pattern P] [--contract-json F | --source S] [--output-dir D]."""
    import json
    import sys
    from pathlib import Path as _Path

    try:
        from azmy.backbone_real.compilers import REGISTRY
    except ModuleNotFoundError:
        print(
            "Error: azmy.backbone_real.compilers is not available in this environment.",
            file=sys.stderr,
        )
        return 1

    if compiler_name not in REGISTRY:
        available = ", ".join(sorted(REGISTRY.keys()))
        print(
            f"Error: unknown compiler '{compiler_name}'. Available: {available}",
            file=sys.stderr,
        )
        return 2

    compiler_obj = REGISTRY[compiler_name]
    supported = tuple(getattr(compiler_obj, "supported_patterns", ()) or ())
    if not supported:
        print(
            f"Error: compiler '{compiler_name}' declares no supported_patterns.",
            file=sys.stderr,
        )
        return 2

    contract: dict
    if contract_json:
        raw = json.loads(_Path(contract_json).read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            print("Error: --contract-json must contain a JSON object.", file=sys.stderr)
            return 2
        contract = dict(raw)
        meta = dict(contract.get("project_metadata") or {})
        meta.setdefault("name", name)
        if pattern:
            meta["selected_pattern"] = pattern
        meta.setdefault("selected_pattern", supported[0])
        contract["project_metadata"] = meta
    else:
        selected_pattern = pattern or supported[0]
        contract = {
            "project_metadata": {
                "name": name,
                "selected_pattern": selected_pattern,
                "description": source or "",
            }
        }

    effective_pattern = (contract.get("project_metadata") or {}).get("selected_pattern")
    if effective_pattern not in supported:
        print(
            f"Error: compiler '{compiler_name}' does not support pattern "
            f"'{effective_pattern}'. Supported: {', '.join(supported)}",
            file=sys.stderr,
        )
        return 2

    out_path = _Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    try:
        generated = compiler_obj.compile(contract, str(out_path))
    except (
        RuntimeError,
        ValueError,
        KeyError,
        AttributeError,
        OSError,
    ) as exc:
        print(f"Error: compile failed: {exc}", file=sys.stderr)
        return 1

    if isinstance(generated, (list, tuple)):
        for item in generated:
            print(item)
    elif generated is not None:
        print(generated)
    return 0


MAX_SWARM_SECRET_FILE_BYTES = 4096


def _load_swarm_bus_secret(
    secret_file: str | None = None,
) -> tuple[bytes | None, str | None, str]:
    """Read and validate base64-encoded swarm secret from file or environment."""
    import base64
    import binascii
    import os
    from pathlib import Path

    if secret_file:
        secret_path = Path(secret_file)
        if not secret_path.is_file():
            return (
                None,
                "Error: bus secret file does not exist or is not a regular file.",
                "file",
            )
        size = secret_path.stat().st_size
        if size == 0 or size > MAX_SWARM_SECRET_FILE_BYTES:
            return None, "Error: bus secret file size is out of bounds.", "file"
        raw = secret_path.read_text(encoding="utf-8").strip()
        source = "file"
    else:
        raw = os.environ.get("AZMY_SWARM_BUS_SECRET", "").strip()
        source = "env"

    if not raw:
        return (
            None,
            "Error: missing AZMY_SWARM_BUS_SECRET environment variable.",
            source,
        )
    try:
        secret = base64.b64decode(raw, validate=True)
    except (binascii.Error, ValueError):
        return None, "Error: invalid base64 in AZMY_SWARM_BUS_SECRET.", source
    if not secret:
        return None, "Error: AZMY_SWARM_BUS_SECRET decodes to empty bytes.", source
    return secret, None, source


def _invoke_swarm_sender(sender: Any, goal: str) -> Any:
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
    required_positional = [p for p in params if p.default is inspect.Parameter.empty]

    if len(required_positional) >= 2 or len(params) >= 2:
        return sender(goal, payload)
    return sender(goal)


def _cmd_swarm(
    action: str,
    goal: str | None = None,
    bus_module: str = "azmy.backbone_real.multi_agent.bus",
    secret_file: str | None = None,
    max_bytes: int | None = None,
    as_json: bool = False,
) -> int:
    """azmy swarm <status|dispatch> [--goal G] [--bus-module M] [--json]."""
    import importlib
    import json
    import sys

    secret, err, secret_source = _load_swarm_bus_secret(secret_file=secret_file)
    if err is not None:
        print(err, file=sys.stderr)
        return 2

    if action == "dispatch" and not (goal and goal.strip()):
        print("Error: --goal is required for 'swarm dispatch'.", file=sys.stderr)
        return 2

    try:
        mod = importlib.import_module(bus_module)
    except ModuleNotFoundError:
        print(
            f"Error: swarm bus module '{bus_module}' is not available.",
            file=sys.stderr,
        )
        return 1

    bus_cls = (
        getattr(mod, "MessageBus", None)
        or getattr(mod, "SwarmBus", None)
        or getattr(mod, "SecureNegotiationBus", None)
    )
    if bus_cls is None:
        print(
            f"Error: no supported bus class exposed by '{bus_module}'.",
            file=sys.stderr,
        )
        return 1

    if max_bytes is not None:
        try:
            bus = bus_cls(max_bytes=max_bytes)
        except TypeError:
            bus = bus_cls()
    else:
        bus = bus_cls()

    too_large_exc = getattr(mod, "MessageTooLarge", None)
    rejected_exc = getattr(mod, "ResultRejected", None)
    bus_max_bytes = getattr(bus, "max_bytes", max_bytes)

    if action == "status":
        payload = {
            "ok": True,
            "module": bus_module,
            "bus_class": type(bus).__name__,
            "secret_validated": True,
            "secret_source": secret_source,
            "secret_bytes": len(secret),
            "max_bytes": bus_max_bytes,
            "has_sanitizer": getattr(bus, "sanitizer", None) is not None,
        }
        print(json.dumps(payload) if as_json else f"swarm status: {payload}")
        return 0

    if action == "dispatch":
        sender = (
            getattr(bus, "dispatch", None)
            or getattr(bus, "publish", None)
            or getattr(bus, "send", None)
        )
        if not callable(sender):
            print(
                f"Error: bus from '{bus_module}' does not implement dispatch/publish/send.",
                file=sys.stderr,
            )
            return 1
        if bus_max_bytes is not None and len(goal.encode("utf-8")) > int(bus_max_bytes):
            print("Error: dispatch payload exceeds bus max_bytes.", file=sys.stderr)
            return 2
        try:
            result = _invoke_swarm_sender(sender, goal)
        except Exception as exc:
            if too_large_exc and isinstance(exc, too_large_exc):
                print(f"Error: message too large: {exc}", file=sys.stderr)
                return 2
            if rejected_exc and isinstance(exc, rejected_exc):
                print(f"Error: result rejected by bus: {exc}", file=sys.stderr)
                return 1
            if isinstance(exc, KeyError):
                print(f"Error: unknown swarm target: {exc}", file=sys.stderr)
                return 1
            raise
        ok = (
            True
            if result is None
            else bool(
                getattr(
                    result,
                    "ok",
                    result.get("ok", True) if isinstance(result, dict) else True,
                )
            )
        )
        payload = {"ok": ok, "goal": goal, "secret_bytes": len(secret)}
        print(json.dumps(payload) if as_json else f"swarm dispatch ok={ok}")
        return 0 if ok else 1

    print(f"Error: unknown swarm action '{action}'.", file=sys.stderr)
    return 2


def cmd_workflow(args: argparse.Namespace) -> int:
    import json

    from azmy.workflow_engine import (
        WorkflowEngineUnavailableError,
        load_workflow_engine_adapter,
    )

    strict = bool(getattr(args, "strict", False))
    try:
        adapter = load_workflow_engine_adapter(allow_fallback=not strict)
    except WorkflowEngineUnavailableError as exc:
        payload = {
            "available": False,
            "mode": "unavailable",
            "strict": strict,
            "error": str(exc),
        }
        if getattr(args, "json", False):
            print(json.dumps(payload, ensure_ascii=False))
        else:
            print(f"workflow: unavailable ({exc})")
        return 2

    payload = {
        "available": bool(adapter.available),
        "mode": "backbone_real" if adapter.available else "fallback",
        "strict": strict,
    }
    if getattr(args, "json", False):
        print(json.dumps(payload, ensure_ascii=False))
    else:
        print(f"workflow: {payload['mode']} (available={payload['available']})")
    return 0


def cmd_sandbox(args: argparse.Namespace) -> int:
    import json

    from azmy.sandbox import SandboxUnavailableError, load_sandbox_adapter

    strict = bool(getattr(args, "strict", False))
    try:
        adapter = load_sandbox_adapter(allow_fallback=not strict)
    except SandboxUnavailableError as exc:
        payload = {
            "available": False,
            "mode": "unavailable",
            "strict": strict,
            "error": str(exc),
        }
        if getattr(args, "json", False):
            print(json.dumps(payload, ensure_ascii=False))
        else:
            print(f"sandbox: unavailable ({exc})")
        return 2

    payload = {
        "available": bool(adapter.available),
        "mode": "backbone_real" if adapter.available else "fallback",
        "strict": strict,
    }
    if getattr(args, "json", False):
        print(json.dumps(payload, ensure_ascii=False))
    else:
        print(f"sandbox: {payload['mode']} (available={payload['available']})")
    return 0


def cmd_security(args: argparse.Namespace) -> int:
    import json

    from azmy.security import SecurityUnavailableError, load_security_adapter

    strict = bool(getattr(args, "strict", False))
    try:
        adapter = load_security_adapter(allow_fallback=not strict)
    except SecurityUnavailableError as exc:
        payload = {
            "available": False,
            "mode": "unavailable",
            "strict": strict,
            "error": str(exc),
        }
        if getattr(args, "json", False):
            print(json.dumps(payload, ensure_ascii=False))
        else:
            print(f"security: unavailable ({exc})")
        return 2

    payload = {
        "available": bool(adapter.available),
        "mode": "backbone_real" if adapter.available else "fallback",
        "strict": strict,
    }
    if getattr(args, "json", False):
        print(json.dumps(payload, ensure_ascii=False))
    else:
        print(f"security: {payload['mode']} (available={payload['available']})")
    return 0


def main():
    parser = argparse.ArgumentParser(
        description="AZMY Ecosystem CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    # ── legacy flags (v3.15.0) — تبقى للتوافق ──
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

    # ── subcommands (v3.16.0) ──
    sub = parser.add_subparsers(dest="cmd", metavar="COMMAND")

    sub.add_parser("version", help="اطبع الإصدار")
    sub.add_parser("capabilities", help="كشف القدرات الحية (JSON)")

    p_del = sub.add_parser("delegate", help="فوّض مهمة عبر LocalTaskDelegation")
    p_del.add_argument("--goal", required=True, help="وصف المهمة")
    p_del.add_argument("--capabilities", default="", help="قدرات مطلوبة، مفصولة بفواصل")

    p_llm = sub.add_parser("llm", help="أوامر LLM")
    llm_sub = p_llm.add_subparsers(dest="llm_cmd", metavar="LLM_COMMAND")
    p_llm_q = llm_sub.add_parser("query", help="استعلام LLM")
    p_llm_q.add_argument("--endpoint", required=True)
    p_llm_q.add_argument("--task", required=True)
    p_llm_q.add_argument(
        "--api-key", default="", help="أو استخدم AZMY_LLM_API_KEY (أكثر أماناً)"
    )

    p_orch = sub.add_parser("orchestrate", help="نفّذ خط عمل عبر Orchestrator")
    p_compile = sub.add_parser("compile", help="جمّع عقداً عبر أحد مجمّعات Backbone")
    p_compile.add_argument("--compiler", required=True, help="اسم المجمّع في REGISTRY")
    p_compile.add_argument("--pattern", default="", help="نمط التجميع المطلوب")
    p_compile.add_argument("--contract-json", default=None, help="مسار ملف عقد JSON")
    p_compile.add_argument("--source", default=None, help="وصف أو مصدر مختصر للعقد")
    p_compile.add_argument(
        "--name", default="azmy_compile", help="اسم المشروع في العقد"
    )
    p_compile.add_argument(
        "--output-dir", default="./compiled_out", help="مجلد الإخراج"
    )
    p_sandbox = sub.add_parser("sandbox", help="Backbone sandbox adapter diagnostics")
    sb_sub = p_sandbox.add_subparsers(dest="sandbox_cmd", metavar="SANDBOX_COMMAND")
    p_sb_status = sb_sub.add_parser(
        "status", help="Inspect sandbox adapter availability"
    )
    p_sb_status.add_argument("--json", action="store_true", help="Emit JSON output")
    p_sb_status.add_argument(
        "--strict", action="store_true", help="Fail with exit code 2 if unavailable"
    )
    p_sb_status.set_defaults(func=cmd_sandbox)

    p_workflow = sub.add_parser(
        "workflow", help="Backbone workflow engine adapter diagnostics"
    )
    wf_sub = p_workflow.add_subparsers(dest="workflow_cmd", metavar="WORKFLOW_COMMAND")
    p_wf_status = wf_sub.add_parser(
        "status", help="Inspect workflow engine adapter availability"
    )
    p_wf_status.add_argument("--json", action="store_true", help="Emit JSON output")
    p_wf_status.add_argument(
        "--strict", action="store_true", help="Fail with exit code 2 if unavailable"
    )
    p_wf_status.set_defaults(func=cmd_workflow)

    p_swarm = sub.add_parser("swarm", help="فحص وإرسال مهام عبر ناقل السرب")
    p_sec = sub.add_parser("security", help="Backbone security adapter diagnostics")
    sec_sub = p_sec.add_subparsers(dest="security_cmd", metavar="SECURITY_COMMAND")
    p_sec_status = sec_sub.add_parser(
        "status", help="Inspect security adapter availability"
    )
    p_sec_status.add_argument("--json", action="store_true", help="Emit JSON output")
    p_sec_status.add_argument(
        "--strict", action="store_true", help="Fail with exit code 2 if unavailable"
    )
    p_sec_status.set_defaults(func=cmd_security)

    p_swarm.add_argument("action", choices=["status", "dispatch"], help="الإجراء")
    p_swarm.add_argument(
        "--goal", "--task", dest="goal", default=None, help="نص المهمة"
    )
    p_swarm.add_argument(
        "--bus-module", default="azmy.backbone_real.multi_agent.bus", help="وحدة الناقل"
    )
    p_swarm.add_argument("--bus-secret-file", default=None, help="مسار ملف سر base64")
    p_swarm.add_argument(
        "--max-bytes", type=int, default=None, help="الحد الأقصى لحجم الرسالة بالبايت"
    )
    p_swarm.add_argument("--json", action="store_true", help="إخراج JSON")
    p_orch.add_argument("--goal", required=True)
    p_orch.add_argument(
        "--compiler", default="langgraph", help="من REGISTRY (10 مترجم)"
    )
    p_orch.add_argument("--provider", default="gemini")
    p_orch.add_argument("--output-dir", default=None)

    args = parser.parse_args()

    # ── 1) subcommands أولاً ──
    if args.cmd == "version":
        sys.exit(_cmd_version())
    if args.cmd == "capabilities":
        sys.exit(_cmd_capabilities())
    if args.cmd == "delegate":
        sys.exit(_cmd_delegate(args.goal, args.capabilities))
    if args.cmd == "llm":
        if args.llm_cmd == "query":
            sys.exit(_cmd_llm_query(args.endpoint, args.task, args.api_key))
        p_llm.print_help()
        sys.exit(2)
    if args.cmd == "orchestrate":
        sys.exit(
            _cmd_orchestrate(args.goal, args.compiler, args.provider, args.output_dir)
        )

    if args.cmd == "compile":
        sys.exit(
            _cmd_compile(
                args.compiler,
                args.pattern,
                args.output_dir,
                contract_json=args.contract_json,
                source=args.source,
                name=args.name,
            )
        )
    if args.cmd == "swarm":
        sys.exit(
            _cmd_swarm(
                args.action,
                goal=args.goal,
                bus_module=args.bus_module,
                secret_file=args.bus_secret_file,
                max_bytes=args.max_bytes,
                as_json=args.json,
            )
        )
    if args.cmd == "workflow":
        sys.exit(cmd_workflow(args))
    if args.cmd == "sandbox":
        sys.exit(cmd_sandbox(args))
    if args.cmd == "security":
        sys.exit(cmd_security(args))

    # ── 2) legacy flags (v3.15.0) ──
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
