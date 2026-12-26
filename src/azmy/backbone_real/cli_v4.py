#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Backbone Agents CLI v4.0 — REGISTRY-based."""
from __future__ import annotations
try:
    from backbone_agents.llm.constants import DEFAULT_COMPILER_MODEL
except ModuleNotFoundError:
    from azmy.backbone_real.llm.constants import DEFAULT_COMPILER_MODEL

import argparse
import json
import os
# Heavy imports moved inside functions for lazy loading (Wave 22)
# from google import genai
# from .linter import lint_all, lint_project, print_report
# from .compilers import REGISTRY, get as get_compiler
import sys
from pathlib import Path

from . import __version__


def resolve_projects_dir(cli_arg):
    from .paths import get_projects_dir
    return get_projects_dir(override=cli_arg, create=False)


def load_contract(projects_dir, project):
    path = projects_dir / project / "contracts.json"
    if not path.exists():
        print(f"❌ المشروع غير موجود: {path}", file=sys.stderr)
        sys.exit(1)
    try:
        return json.loads(path.read_text(encoding="utf-8")), path
    except json.JSONDecodeError as e:
        print(f"❌ JSON معطوب في {path}: {e}", file=sys.stderr)
        sys.exit(2)

def cmd_lint(args):
    from .linter import lint_all, print_report
    projects_dir = resolve_projects_dir(args.projects_dir)
    contract, path = load_contract(projects_dir, args.project)
    result = lint_all(str(path.parent))
    print_report(result, args.project)
    sys.exit(0 if result["passed"] or args.lenient else 2)


def cmd_export(args):
    from .linter import lint_all, print_report
    from .compilers import REGISTRY, get as get_compiler

    projects_dir = resolve_projects_dir(args.projects_dir)
    contract, path = load_contract(projects_dir, args.project)
    result = lint_all(str(path.parent))
    print_report(result, args.project)
    if not result["passed"] and not args.force:
        print("❌ العقد معيب — توقف التوليد. استخدم --force.", file=sys.stderr)
        sys.exit(2)
    target = args.target
    if target not in REGISTRY:
        print(f"❌ المُصدّر غير متاح: {target}. المتاح: {sorted(REGISTRY)}", file=sys.stderr)
        sys.exit(2)
    output_dir = (Path(args.output_dir).expanduser().resolve()
                  if args.output_dir else (projects_dir / args.project / "generated"))
    print(f"\n🔧 تصدير إلى {target} → {output_dir}")

    # v4.2d: Optimization Passes (اختياري)
    if getattr(args, "optimize", False):
        from .ir.passes import optimize as ir_optimize
        from .compilers.base import to_ir
        ir = to_ir(contract)
        ir_opt = ir_optimize(ir)
        print(f"   ⚡ محسّن: {len(ir.nodes)} → {len(ir_opt.nodes)} nodes")
        contract = ir_opt

    from .metrics import track as _trk
    with _trk(f"export:{target}"):
        paths = get_compiler(target).compile(contract, output_dir)
    # Self-check after export (Rule 47/50)
    if getattr(args, "self_check", True):
        from .self_healing import self_check as _sc
        _result = _sc(args.project, resolve_projects_dir(getattr(args, "projects_dir", None)))
        if not _result.passed:
            print(f"⚠️  self-check failed after export:", file=sys.stderr)
            for f in _result.failures:
                print(f"   - {f}", file=sys.stderr)
            if getattr(args, "strict", False):
                print("❌ --strict: aborting", file=sys.stderr)
                sys.exit(1)
        else:
            print(f"✅ self-check: {len(_result.checks)} checks passed")
    for p in paths:
        print(f"   ✅ {p}")

    # v4.3: توليد اختبارات pytest (إن طُلب)
    if getattr(args, "tests", False):
        from .compilers.test_generator import generate_tests
        tests_code = generate_tests(contract, args.project)
        tests_file = output_dir / f"test_{args.project}_generated.py"
        tests_file.write_text(tests_code, encoding="utf-8")
        print(f"   ✅ {tests_file}")


def cmd_run(args):
    """تشغيل وكيل فعلي."""
    import requests
    import json as json_lib
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        print("❌ GOOGLE_API_KEY غير مضبوط", file=sys.stderr)
        sys.exit(2)
    projects_dir = resolve_projects_dir(args.projects_dir)
    project_dir = projects_dir / args.project
    contract_path = project_dir / "contracts.json"
    if not contract_path.is_file():
        print("❌ العقد غير موجود:", contract_path, file=sys.stderr)
        sys.exit(2)
    contract = json_lib.loads(contract_path.read_text(encoding="utf-8"))
    pattern = contract.get("project_metadata", {}).get("selected_pattern", "router")
    agents = contract.get("agents", [])
    user_input = args.topic or "مرحباً"
    print("🎯 النمط:", pattern)
    print("📝 المدخل:", user_input)
    agent = agents[0] if agents else {"identity": "مساعد"}
    name = agent.get("identity", "مساعد")
    prompt = "أنت " + name + ". المهمة: " + user_input
    model_name = os.getenv("BACKBONE_LLM_MODEL", DEFAULT_COMPILER_MODEL)
    url = "https://generativelanguage.googleapis.com/v1beta/models/" + model_name + ":generateContent"
    headers = {"Content-Type": "application/json; charset=utf-8", "x-goog-api-key": api_key}
    payload = {"contents": [{"role": "user", "parts": [{"text": prompt}]}]}
    body = json_lib.dumps(payload, ensure_ascii=False).encode("utf-8")
    from .metrics import track
    try:
        with track("run", model=model_name) as _m:
            r = requests.post(url, data=body, headers=headers, timeout=30)
            r.raise_for_status()
            data = r.json()
            _usage = data.get("usageMetadata", {})
            _m.tokens_in = _usage.get("promptTokenCount", 0)
            _m.tokens_out = _usage.get("candidatesTokenCount", 0)
        print("DEBUG response:", json_lib.dumps(data, ensure_ascii=False)[:500])
        try:
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            print("🤖 الرد:")
            print(text)
        except (KeyError, IndexError):
            print("🤖 الرد: unknown (structure error)")
            print("Keys in data:", list(data.keys()) if isinstance(data, dict) else type(data))
    except Exception as e:
        print("❌ خطأ:", str(e), file=sys.stderr)
        sys.exit(1)


def cmd_patterns(args):
    from .compilers import REGISTRY
    from .compilers import REGISTRY
    print("📐 الأنماط المدعومة:")
    print("   1. router     — وكيل تصنيف + توجيه شرطي")
    print("   2. debate     — مناظرة 3 أدوار + حلقة + حكم")
    print("   3. sequential — تدفق خطي A → B → C → END")


def cmd_schema(args):
    """طباعة JSON Schema للعقود."""
    from pathlib import Path
    import json
    schema_path = Path(__file__).parent / "schema" / "contracts.schema.json"
    if not schema_path.is_file():
        print("❌ لم أجد المخطط", file=sys.stderr)
        sys.exit(1)
    print(schema_path.read_text(encoding="utf-8"))


def cmd_projects(args):
    projects_dir = resolve_projects_dir(args.projects_dir)
    print(f"📂 المشاريع في {projects_dir}:")
    if not projects_dir.is_dir():
        print("   (المجلد غير موجود)")
        return
    for entry in sorted(projects_dir.iterdir()):
        contract = entry / "contracts.json"
        if not contract.is_file():
            continue
        try:
            data = json.loads(contract.read_text(encoding="utf-8"))
            pattern = data.get("project_metadata", {}).get("selected_pattern", "?")
            n = len(data.get("agents", []))
            print(f"   - {entry.name:40} [{pattern:10}] {n} وكيل")
        except Exception:
            print(f"   - {entry.name:40} [JSON معطوب]")


def cmd_judge(args):
    """تقييم رد بواسطة Gemini (v4.8)."""
    from .judge import judge
    if getattr(args, "trace", False):
        from .telemetry import setup_telemetry
        use_tree = getattr(args, "format", "json") == "tree"
        setup_telemetry(console=not use_tree, in_memory=use_tree)
    criteria = {c.strip(): c.strip() for c in args.criteria.split(",")}
    print(f"📊 تقييم الرد ({len(criteria)} معيار)...")
    try:
        result = judge(args.response, criteria)
        for name, score in result["scores"].items():
            print(f"   {name}: {score}/10")
        print(f"   overall: {result['overall']}/10")
        print()
        print(f"📝 التبرير: {result.get('reasoning', '?')[:300]}")
        if getattr(args, "trace", False) and getattr(args, "format", "json") == "tree":
            from .telemetry import format_trace
            print()
            print(format_trace())
    except Exception as e:
        print(f"❌ فشل: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(2)


def cmd_metrics(args):
    """عرض Metrics التجميعية (v4.12)."""
    from .metrics import aggregate, reset
    if args.reset:
        reset()
        print("✅ Metrics reset")
        return
    agg = aggregate()
    if agg["count"] == 0:
        print("(لا metrics — استخدم backbone judge أولاً)")
        return
    print(f"📊 Metrics ({agg['count']} استدعاء)")
    print(f"   total_duration: {agg['total_duration_ms']:.1f}ms")
    print(f"   total_tokens_in: {agg['total_tokens_in']}")
    print(f"   total_tokens_out: {agg['total_tokens_out']}")
    print(f"   total_cost: ${agg['total_cost_usd']:.6f}")
    print()
    print("📋 By operation:")
    for op, data in agg["by_operation"].items():
        print(f"   {op}: {data['count']} استدعاء، {data['duration_ms']:.0f}ms، ${data['cost_usd']:.6f}")


def cmd_serve(args):
    """Web UI — خادم HTTP (v4.14)."""
    from .serve import run_server
    run_server(host=args.host, port=args.port)


def cmd_status(args):
    from .compilers import REGISTRY
    print("🎯 Backbone Agents — الحالة")
    print("=" * 50)
    print(f"📦 الإصدار: {__version__}")
    print(f"🐍 Python: {sys.version.split()[0]}")
    print(f"🔑 GOOGLE_API_KEY: {'✅' if os.getenv('GOOGLE_API_KEY') else '❌'}")
    print(f"🤖 النموذج: {os.getenv('BACKBONE_LLM_MODEL', 'gemini-3.5-flash-lite')}")
    print()
    print(f"🔧 المُصدّرات المسجلة ({len(REGISTRY)}):")
    for name, plugin in sorted(REGISTRY.items()):
        if hasattr(plugin, "supported_patterns"):
            patterns = ", ".join(plugin.supported_patterns)
        else:
            # Fallback: some compilers expose supports_pattern() as a method
            candidates = ("router", "sequential", "debate", "composite")
            patterns = ", ".join(p for p in candidates if plugin.supports_pattern(p))
        print(f"   ✅ {name:15} → {patterns}")
    print()
    projects_dir = resolve_projects_dir(getattr(args, "projects_dir", None))
    print(f"📂 مجلد المشاريع: {projects_dir}")
    if projects_dir.is_dir():
        count = sum(1 for p in projects_dir.iterdir() if (p / "contracts.json").is_file())
        print(f"   {count} مشروع")


def cmd_init(args):
    from .templates import get_template, TEMPLATES
    if args.template not in TEMPLATES:
        print(f"❌ القالب غير معروف: {args.template}", file=sys.stderr)
        print(f"   المتاح: {TEMPLATES}", file=sys.stderr)
        sys.exit(2)
    projects_dir = resolve_projects_dir(args.projects_dir)
    project_dir = projects_dir / args.name
    if project_dir.exists():
        print(f"❌ المشروع موجود مسبقاً: {project_dir}", file=sys.stderr)
        sys.exit(2)
    project_dir.mkdir(parents=True)
    contract = get_template(args.template)
    contract["project_metadata"]["name"] = args.name
    (project_dir / "contracts.json").write_text(
        json.dumps(contract, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"✅ مشروع جديد: {project_dir}")
    print(f"   العقد: contracts.json (نمط: {args.template})")
    print(f"   التالي: backbone lint {args.name} --projects-dir {projects_dir}")


def cmd_mesh(args):
    """شبكة Mesh المحلية (P2P)."""
    from .mesh.node import MeshNode

    node = MeshNode(args.node_id, port=args.port, role=args.role)
    print("🌐 Mesh Node:", args.node_id)
    print("   Port:", args.port)
    print("   Role:", args.role)
    print()

    if not node.start():
        print("❌ فشل بدء الشبكة", file=sys.stderr)
        sys.exit(1)

    print("✅ الشبكة جاهزة (listening)")
    print("   (Ctrl+C للإيقاف)")
    print()

    try:
        peers = node.discover(timeout=3.0)
        print("🔍 الاكتشاف:", len(peers), "peer(s)")
        for p in peers:
            print("   -", p)
        state = {"role": args.role}
        count = node.broadcast_state(state)
        print("📡 بث الحالة:", count, "peer(s)")
    except KeyboardInterrupt:
        print("👋 إيقاف...")
    finally:
        node.stop()

def cmd_simulate(args):
    """محاكاة ميدانية للعقد (بيانات وهمية، سيناريوهات عدائية)."""
    from .simulator.simulator import simulate
    import json as _json
    from pathlib import Path as _Path

    projects_dir = resolve_projects_dir(args.projects_dir)
    project_dir = projects_dir / args.project
    contract_path = project_dir / "contracts.json"
    if not contract_path.is_file():
        print(f'❌ العقد غير موجود: {contract_path}', file=sys.stderr)
        sys.exit(2)

    contract = _json.loads(contract_path.read_text(encoding='utf-8'))
    scenarios = args.scenarios.split(',') if args.scenarios else None

    print(f'🧪 محاكاة العقد: {args.project}')
    print(f'   النمط: {contract.get("project_metadata", {}).get("selected_pattern", "?")}')
    print()

    report = simulate(contract, scenarios)

    # عرض النتائج
    for r in report['scenarios']:
        status_icon = '✅' if r['status'] == 'pass' else '❌'
        print(f'{status_icon} {r["scenario"]:15} | input: {r["input_length"]:6} | {r["status"]}')
        if r['status'] == 'fail':
            print(f'   خطأ: {r.get("error", "?")}')

    print()
    print(f'📊 النتيجة: {report["passed"]}/{report["total"]} ✅')
    if report['failed'] > 0:
        print(f'   ⚠️ فشل: {report["failed"]}')
        sys.exit(1)

def cmd_transpile(args):
    """ترجمة كود من إطار إلى آخر عبر IR."""
    from .transpiler.transpiler import transpile_file
    from pathlib import Path as _Path

    source = _Path(args.input)
    if not source.is_file():
        print(f'❌ الملف غير موجود: {source}', file=sys.stderr)
        sys.exit(2)

    print(f'🔄 Transpile: {args.from_framework} → {args.to_framework}')
    print(f'   Input: {source}')
    print()

    try:
        code = transpile_file(source, args.from_framework, args.to_framework)
    except Exception as e:
        print(f'❌ خطأ: {e}', file=sys.stderr)
        sys.exit(1)

    output_path = _Path(args.output) if args.output else source.with_name(f"{source.stem}_{args.to_framework}.py")
    output_path.write_text(code, encoding='utf-8')
    print(f'✅ تم الحفظ: {output_path}')

def cmd_domain(args):
    """توليد عقد مجال جديد من وصف نصي (Gemini)."""
    from .domain.generator import generate_contract
    from .crypto import sign_file
    import json as _json
    from pathlib import Path as _Path

    print(f'🧠 توليد عقد للمجال: {args.name}')
    print(f'   الوصف: {args.description}')
    print(f'   النمط: {args.pattern}')
    print()

    try:
        contract = generate_contract(args.name, args.description, args.pattern)
    except Exception as e:
        print(f'❌ خطأ في التوليد: {e}', file=sys.stderr)
        sys.exit(1)

    # حفظ العقد
    projects_dir = resolve_projects_dir(args.projects_dir)
    project_dir = projects_dir / args.name
    project_dir.mkdir(parents=True, exist_ok=True)
    contract_path = project_dir / "contracts.json"
    contract_path.write_text(_json.dumps(contract, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'✅ تم حفظ العقد: {contract_path}')

    # توقيع (إذا وُجد BACKBONE_PRIVATE_KEY)
    import os
    priv = os.getenv('BACKBONE_PRIVATE_KEY')
    if priv:
        sign_file(contract_path, priv)
        print(f'✅ تم توقيع العقد')
    else:
        print('⚠️ BACKBONE_PRIVATE_KEY غير مضبوط — العقد غير موقّع')

    # عدّ الوكلاء
    n_agents = len(contract.get('agents', []))
    print(f'📊 الوكلاء: {n_agents}')
    print(f'📊 النمط: {contract.get("project_metadata", {}).get("selected_pattern", "?")}')
    print()
    print(f'التالي: backbone lint {args.name} --projects-dir {projects_dir}')

def cmd_audit(args):
    """تدقيق جنائي لسجل الجلسة (Merkle)."""
    from .audit.ledger import AuditLedger
    ledger = AuditLedger(args.session_id)
    if args.verify_integrity:
        ok, msg = ledger.verify()
        if ok:
            print(f'✅ {msg}')
        else:
            print(f'❌ {msg}', file=sys.stderr)
            sys.exit(1)
    else:
        stats = ledger.stats()
        print(f'📋 session: {stats["session_id"]}')
        print(f'   leaves: {stats["leaves"]}')
        print(f'   root: {stats["root"]}')
        print(f'   ledger: {stats["ledger_path"]}')


def cmd_seal(args):
    """توقيع صارم للعقد + الكود المولد."""
    from .crypto import sign_file
    import os
    from pathlib import Path as _Path
    private_key = args.private_key or os.getenv('BACKBONE_PRIVATE_KEY')
    if not private_key:
        print('❌ BACKBONE_PRIVATE_KEY غير مضبوط', file=sys.stderr)
        sys.exit(2)
    path = _Path(args.target)
    if not path.is_file():
        print(f'❌ الملف غير موجود: {path}', file=sys.stderr)
        sys.exit(2)
    sign_file(path, private_key)
    print(f'✅ تم ختم الملف: {path}')

def cmd_sign(args):
    """توقيع عقد باستخدام Ed25519."""
    from .crypto import sign_file
    import os
    private_key = args.private_key or os.getenv('BACKBONE_PRIVATE_KEY')
    if not private_key:
        print('❌ BACKBONE_PRIVATE_KEY غير مضبوط', file=sys.stderr)
        sys.exit(2)
    path = Path(args.contract)
    if not path.is_file():
        print(f'❌ العقد غير موجود: {path}', file=sys.stderr)
        sys.exit(2)
    sign_file(path, private_key)
    print(f'✅ تم توقيع العقد: {path}')


def cmd_verify(args):
    """التحقق من توقيع عقد."""
    from .crypto import verify_file
    import os
    public_key = args.public_key or os.getenv('BACKBONE_PUBLIC_KEY')
    if not public_key:
        print('❌ BACKBONE_PUBLIC_KEY غير مضبوط', file=sys.stderr)
        sys.exit(2)
    ok, msg = verify_file(Path(args.contract), public_key)
    if ok:
        print(f'✅ {msg}')
    else:
        print(f'❌ {msg}', file=sys.stderr)
        sys.exit(1)

def cmd_schedule(args):
    """الجدولة — استيقاظ تلقائي لفحص النظام."""
    from .scheduler.commands import (
        cmd_schedule_set, cmd_schedule_list, cmd_schedule_remove,
    )
    action = getattr(args, "schedule_action", None)
    if action == "set":
        return cmd_schedule_set(args)
    if action == "list":
        return cmd_schedule_list(args)
    if action == "remove":
        return cmd_schedule_remove(args)
    if action == "run":
        from .scheduler.executor import run_due
        report = run_due()
        if not report:
            print("لا توجد جداول مستحقة الآن.")
            return 0
        for r in report:
            status = r.get("status", "?")
            if status == "ok":
                print(f"✓ {r['task']} ({r['id']})")
            elif status == "unknown_task":
                print(f"⚠ {r['id']}: مهمة غير معروفة: {r['task']}")
            else:
                print(f"✗ {r['id']}: {r.get('error', '?')}")
        return 0
    print("الأوامر: set, list, remove, run")
    return 0


def cmd_brain(args):
    """العقل المركزي — يوزّع نصاً حراً على الأدوات."""
    from .core.brain import Brain
    brain = Brain()
    # ربط المعالجات الموجودة
    def _vision(intent):
        return f"[vision] {intent.raw} — needs analyze (not yet wired)"
    def _pdf(intent):
        return f"[pdf] {intent.raw} — needs analyze (not yet wired)"
    def _lint(intent):
        return f"[lint] {intent.raw} — run: backbone lint <project>"
    def _export(intent):
        return f"[export] {intent.raw} — run: backbone export <project>"
    def _selfcheck(intent):
        from .self_healing.checker import self_check
        from pathlib import Path
        projects_dir = Path.home() / "backbone-examples"
        if not projects_dir.is_dir():
            return "[selfcheck] no projects dir"
        results = []
        for p in sorted(projects_dir.iterdir()):
            if p.is_dir():
                try:
                    r = self_check(p.name, projects_dir=projects_dir)
                    results.append((p.name, bool(r.passed)))
                except Exception:
                    results.append((p.name, False))
        return f"[selfcheck] checked {len(results)} projects"
    def _schedule(intent):
        t = intent.entities.get("time", "02:00")
        return f"[schedule] at {t} — run: backbone schedule set --at {t} --task selfcheck"
    def _status(intent):
        return "[status] run: backbone status"
    brain.register_handler("vision", _vision)
    brain.register_handler("pdf", _pdf)
    brain.register_handler("lint", _lint)
    brain.register_handler("export", _export)
    brain.register_handler("selfcheck", _selfcheck)
    brain.register_handler("schedule", _schedule)
    brain.register_handler("status", _status)
    result = brain.run(args.text)
    print(f"النية: {result.intent.category} (ثقة: {result.intent.confidence:.2f})")
    if result.intent.entities:
        print(f"الكيانات: {result.intent.entities}")
    if result.dispatched:
        print(f"✓ {result.result}")
        return 0
    print(f"✗ {result.error}")
    return 1


def cmd_zeroize(args):
    """Zeroization — مسح آمن لملف (DoD 5220.22-M)."""
    from .zeroize import secure_erase
    passes = getattr(args, "passes", 3)
    confirm = getattr(args, "confirm", False)
    if not confirm:
        print(f"⚠ هذا سيمسح '{args.file}' نهائياً ({passes} تمريرات).")
        print("  للتأكيد، أضف --confirm")
        return 1
    result = secure_erase(args.file, passes=passes)
    if result.erased:
        print(f"✓ مسح '{result.path}' ({result.passes} تمريرات، {result.bytes_written} بايت)")
        return 0
    for e in result.errors:
        print(f"✗ {e}")
    return 1


def cmd_decompile(args):
    """استخراج عقد من كود مولّد (v6.1)."""
    from .ast import decompile

    source_path = Path(args.source)
    if not source_path.is_file():
        print(f"❌ الملف غير موجود: {source_path}", file=sys.stderr)
        sys.exit(1)

    source = source_path.read_text(encoding='utf-8')
    try:
        contract = decompile(source, framework=args.framework)
    except ValueError as e:
        print(f"❌ فشل التحليل: {e}", file=sys.stderr)
        sys.exit(2)

    # إذا --output محدد، اكتب ملفاً
    if args.output:
        out_path = Path(args.output)
        import json
        out_path.write_text(
            json.dumps(contract, ensure_ascii=False, indent=2),
            encoding='utf-8',
        )
        print(f"✅ العقد المحلّل: {out_path}")
        print(f"   الوكلاء: {len(contract['agents'])}")
        print(f"   النمط: {contract['project_metadata']['selected_pattern']}")
        print(f"   الحواف: {len(contract['edges'])}")
    else:
        import json
        print(json.dumps(contract, ensure_ascii=False, indent=2))


def cmd_evolve(args):
    """تطور العقد: يقرأ metrics + contract ويقترح تحسينات."""
    from .evolve.heuristics import analyze as heur_analyze
    from .evolve.analyzer import analyze_with_gemini
    from .evolve.applier import apply_plan

    if args.apply and args.dry_run:
        print("❌ لا يمكن استخدام --apply و --dry-run معاً", file=sys.stderr)
        sys.exit(2)

    # Resolve project dir (same logic as other commands)
    projects_dir = resolve_projects_dir(args.projects_dir)
    project_dir = projects_dir / args.project
    if not project_dir.exists():
        print(f"❌ مشروع غير موجود: {project_dir}", file=sys.stderr)
        sys.exit(1)

    contract_file = project_dir / "contracts.json"
    if not contract_file.exists():
        contract_file = project_dir / "contract.json"
    if not contract_file.exists():
        print(f"❌ عقد غير موجود: neither contracts.json nor contract.json in {project_dir}", file=sys.stderr)
        sys.exit(1)
    import json as _json
    contract = _json.loads(contract_file.read_text(encoding="utf-8"))

    metrics_file = project_dir / "metrics.json"
    metrics = {}
    if metrics_file.exists():
        metrics = _json.loads(metrics_file.read_text(encoding="utf-8"))
    metrics.setdefault("project", args.project)

    # Choose analyzer
    if args.offline:
        plan = heur_analyze(contract, metrics)
    else:
        plan = analyze_with_gemini(contract, metrics)
        if not plan.gemini_used:
            print("ℹ️  Gemini غير متاح — تم الرجوع إلى heuristics", file=sys.stderr)

    # Apply (dry-run by default)
    dry_run = not args.apply
    result = apply_plan(
        plan,
        contract,
        dry_run=dry_run,
        sign=args.sign,
        force=args.force,
        private_key_b64=getattr(args, "key", None),
    )

    # Output
    if args.json:
        print(_json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"🌐 مشروع: {args.project}")
        print(f"   المولّد: {plan.generated_by}  (Gemini: {plan.gemini_used})")
        print(f"   الاقتراحات الخام: {len(plan.suggestions)}")
        print(f"   بعد حل التعارضات: {len(result['kept'])}")
        print(f"   التعارضات: {len(result['conflicts'])}")
        if dry_run:
            print(f"   [DRY-RUN] لم يُكتب شيء. استخدم --apply للتطبيق.")
        else:
            print(f"   المطبقة: {len(result['applied'])}")
            print(f"   المتخطاة: {len(result['skipped'])}")
            if result.get("signature"):
                print(f"   التوقيع: {result['signature'][:32]}...")
        for s in result["kept"]:
            print(f"     - {s['type']}: {s['target']} ({s['from_value']} → {s['to_value']})")
        for c in result["conflicts"]:
            print(f"     ⚠️  تعارض agent[{c['agent_index']}]: {c['reason']}")

    # Persist if --apply
    if args.apply and not dry_run:
        import json as _json2
        evolved = project_dir / "contract.evolved.json"
        evolved.write_text(_json2.dumps(result["contract"], ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"✅ كُتب: {evolved}")
        if result.get("signature"):
            sig_file = project_dir / "contract.evolved.sig"
            sig_file.write_text(result["signature"], encoding="utf-8")
            print(f"✅ التوقيع: {sig_file}")


def cmd_test(args):
    """توليد اختبارات pytest تلقائياً من العقد."""
    from pathlib import Path as _Path

    projects_dir = resolve_projects_dir(getattr(args, "projects_dir", None))
    project_dir = projects_dir / args.project
    if not project_dir.exists():
        print(f"❌ مشروع غير موجود: {project_dir}", file=sys.stderr)
        sys.exit(1)

    contract_file = project_dir / "contracts.json"
    if not contract_file.exists():
        print(f"❌ عقد غير موجود: {contract_file}", file=sys.stderr)
        sys.exit(1)

    import json as _json
    contract = _json.loads(contract_file.read_text(encoding="utf-8"))
    pattern = contract.get("project_metadata", {}).get("selected_pattern", "?")
    agents = contract.get("agents", [])

    tests_dir = project_dir / "tests"
    tests_dir.mkdir(exist_ok=True)
    test_file = tests_dir / f"test_{args.project}.py"

    lines = []
    lines.append("# -*- coding: utf-8 -*-")
    lines.append('"""Auto-generated tests for ' + args.project + ' (pattern: ' + pattern + ')."""')
    lines.append("")
    lines.append("import json")
    lines.append("from pathlib import Path")
    lines.append("")
    lines.append("")
    lines.append("PROJECT = " + repr(args.project))
    lines.append("CONTRACT_PATH = Path(__file__).parent.parent / 'contracts.json'")
    lines.append("")
    lines.append("")
    lines.append("def test_contract_exists():")
    lines.append("    assert CONTRACT_PATH.exists(), 'contracts.json missing'")
    lines.append("")
    lines.append("")
    lines.append("def test_contract_valid_json():")
    lines.append("    c = json.loads(CONTRACT_PATH.read_text(encoding='utf-8'))")
    lines.append("    assert 'project_metadata' in c")
    lines.append("    assert 'agents' in c")
    lines.append("")
    lines.append("")
    lines.append("def test_pattern():")
    lines.append("    c = json.loads(CONTRACT_PATH.read_text(encoding='utf-8'))")
    lines.append("    assert c['project_metadata']['selected_pattern'] == " + repr(pattern))
    lines.append("")
    lines.append("")
    lines.append("def test_agents_count():")
    lines.append("    c = json.loads(CONTRACT_PATH.read_text(encoding='utf-8'))")
    lines.append("    assert len(c['agents']) == " + str(len(agents)))
    lines.append("")
    lines.append("")
    lines.append("def test_agents_have_role_id():")
    lines.append("    c = json.loads(CONTRACT_PATH.read_text(encoding='utf-8'))")
    lines.append("    for a in c['agents']:")
    lines.append("        assert 'role_id' in a, 'agent missing role_id'")
    lines.append("        assert a['role_id'], 'empty role_id'")
    lines.append("")
    lines.append("")
    lines.append("def test_signature_present():")
    lines.append("    c = json.loads(CONTRACT_PATH.read_text(encoding='utf-8'))")
    lines.append("    assert 'signature' in c, 'contract not signed'")
    lines.append("")

    test_file.write_text(chr(10).join(lines), encoding="utf-8")
    print(f"✅ tests written: {test_file}")
    print(f"   run: pytest {test_file} -v")


def cmd_optimize(args):
    """تحسين العقد: DCE + edge folding + redundancy removal."""
    from pathlib import Path as _Path
    import json as _json

    projects_dir = resolve_projects_dir(getattr(args, "projects_dir", None))
    project_dir = projects_dir / args.project
    if not project_dir.exists():
        print(f"❌ مشروع غير موجود: {project_dir}", file=sys.stderr)
        sys.exit(1)

    contract_file = project_dir / "contracts.json"
    if not contract_file.exists():
        print(f"❌ عقد غير موجود: {contract_file}", file=sys.stderr)
        sys.exit(1)

    contract = _json.loads(contract_file.read_text(encoding="utf-8"))
    agents = contract.get("agents", [])
    edges = contract.get("edges", [])

    # 1) DCE: remove edges pointing to non-existent agents
    agent_ids = {a.get("role_id") for a in agents}
    edges_before = len(edges)
    edges = [e for e in edges if e.get("from") in agent_ids and e.get("to") in agent_ids]
    removed_invalid = edges_before - len(edges)

    # 2) Redundancy: remove duplicate edges
    seen = set()
    edges_dedup = []
    for e in edges:
        key = (e.get("from"), e.get("to"))
        if key not in seen:
            seen.add(key)
            edges_dedup.append(e)
    removed_dupes = len(edges) - len(edges_dedup)
    edges = edges_dedup

    # 3) Edge folding: if A->B and B->C and B has no other edges, replace with A->C
    # (only if B is not a target of other agents)
    in_degree = {}
    out_degree = {}
    for e in edges:
        f, t = e.get("from"), e.get("to")
        out_degree[f] = out_degree.get(f, 0) + 1
        in_degree[t] = in_degree.get(t, 0) + 1

    folded = 0
    new_edges = []
    skip = set()
    for e in edges:
        f, t = e.get("from"), e.get("to")
        if f in skip or t in skip:
            continue
        # Try to fold A->B->C
        if out_degree.get(t, 0) == 1 and in_degree.get(t, 0) == 1:
            # find B->C
            for e2 in edges:
                if e2.get("from") == t:
                    new_edges.append({"from": f, "to": e2.get("to")})
                    skip.add(t)
                    folded += 1
                    break
            else:
                new_edges.append(e)
        else:
            new_edges.append(e)
    edges = new_edges

    # 4) Update contract
    optimized = dict(contract)
    optimized["edges"] = edges

    # 5) Write output
    out_file = project_dir / "contracts.optimized.json"
    out_file.write_text(_json.dumps(optimized, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"🌐 مشروع: {args.project}")
    print(f"   وكلاء: {len(agents)}")
    print(f"   إزالة edges غير صالحة: {removed_invalid}")
    print(f"   إزالة edges مكررة: {removed_dupes}")
    print(f"   طي edges: {folded}")
    print(f"   النتيجة: {out_file}")
    if args.apply:
        contract_file.write_text(_json.dumps(optimized, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"✅ تم التطبيق على: {contract_file}")


def cmd_visualize(args):
    """عرض العقد كـ ASCII أو Mermaid."""
    from pathlib import Path as _Path
    import json as _json

    projects_dir = resolve_projects_dir(getattr(args, "projects_dir", None))
    project_dir = projects_dir / args.project
    if not project_dir.exists():
        print(f"❌ مشروع غير موجود: {project_dir}", file=sys.stderr)
        sys.exit(1)

    contract_file = project_dir / "contracts.json"
    if not contract_file.exists():
        print(f"❌ عقد غير موجود: {contract_file}", file=sys.stderr)
        sys.exit(1)

    contract = _json.loads(contract_file.read_text(encoding="utf-8"))
    agents = contract.get("agents", [])
    edges = contract.get("edges", [])
    pattern = contract.get("project_metadata", {}).get("selected_pattern", "?")

    fmt = getattr(args, "format", "ascii")

    if fmt == "mermaid":
        lines = ["graph LR"]
        for a in agents:
            lines.append("    " + a.get("role_id", "?") + "[" + a.get("role_id", "?") + "]")
        for e in edges:
            lines.append("    " + e.get("from", "?") + " --> " + e.get("to", "?"))
        output = "\n".join(lines)
    else:
        # ASCII
        lines = []
        lines.append(f"=== {args.project} ({pattern}) ===")
        lines.append("")
        lines.append("Agents:")
        for a in agents:
            lines.append("  - " + a.get("role_id", "?"))
        lines.append("")
        lines.append("Edges:")
        for e in edges:
            lines.append("  " + e.get("from", "?") + " --> " + e.get("to", "?"))
        output = "\n".join(lines)

    if args.output:
        _Path(args.output).write_text(output, encoding="utf-8")
        print(f"✅ written to {args.output}")
    else:
        print(output)


def cmd_benchmark(args):
    """قياس أداء المترجمات."""
    import time as _time
    from .compilers import get as get_compiler

    projects_dir = resolve_projects_dir(getattr(args, "projects_dir", None))
    project_dir = projects_dir / args.project
    if not project_dir.exists():
        print(f"❌ مشروع غير موجود: {project_dir}", file=sys.stderr)
        sys.exit(1)

    contract_file = project_dir / "contracts.json"
    if not contract_file.exists():
        print(f"❌ عقد غير موجود: {contract_file}", file=sys.stderr)
        sys.exit(1)

    import json as _json
    contract = _json.loads(contract_file.read_text(encoding="utf-8"))

    iterations = getattr(args, "iterations", 3)
    targets = ["langgraph", "pydantic_ai", "crewai", "autogen", "edge"]

    print(f"🌐 مشروع: {args.project} (iterations={iterations})")
    print("")
    print(f"{'target':<15} {'mean_ms':>10} {'min_ms':>10}")
    print("-" * 40)

    import tempfile
    import shutil

    results = {}
    for target in targets:
        try:
            compiler = get_compiler(target)
        except Exception as e:
            print(f"{target:<15} {'(unavailable)':>20}")
            continue

        times = []
        for _ in range(iterations):
            tmp = tempfile.mkdtemp()
            try:
                t0 = _time.perf_counter()
                compiler.compile(contract, tmp)
                t1 = _time.perf_counter()
                times.append((t1 - t0) * 1000)
            except Exception as e:
                times.append(-1)
            finally:
                shutil.rmtree(tmp, ignore_errors=True)

        valid = [t for t in times if t >= 0]
        if valid:
            mean = sum(valid) / len(valid)
            mn = min(valid)
            print(f"{target:<15} {mean:>10.2f} {mn:>10.2f}")
            results[target] = {"mean_ms": mean, "min_ms": mn, "n": len(valid)}
        else:
            print(f"{target:<15} {'(failed)':>20}")

    if getattr(args, "format", "text") == "json":
        print("")
        print(_json.dumps(results, indent=2))


def cmd_doc(args):
    """توليد README.md من العقد."""
    from pathlib import Path as _Path
    import json as _json

    projects_dir = resolve_projects_dir(getattr(args, "projects_dir", None))
    project_dir = projects_dir / args.project
    if not project_dir.exists():
        print(f"❌ مشروع غير موجود: {project_dir}", file=sys.stderr)
        sys.exit(1)

    contract_file = project_dir / "contracts.json"
    if not contract_file.exists():
        print(f"❌ عقد غير موجود: {contract_file}", file=sys.stderr)
        sys.exit(1)

    contract = _json.loads(contract_file.read_text(encoding="utf-8"))
    meta = contract.get("project_metadata", {})
    pattern = meta.get("selected_pattern", "?")
    desc = meta.get("description", "")
    agents = contract.get("agents", [])
    edges = contract.get("edges", [])

    lines = []
    lines.append("# " + args.project)
    lines.append("")
    if desc:
        lines.append(desc)
        lines.append("")
    lines.append("## النمط")
    lines.append("")
    lines.append("`" + pattern + "`")
    lines.append("")
    lines.append("## الوكلاء (" + str(len(agents)) + ")")
    lines.append("")
    lines.append("| role_id | identity | in_scope |")
    lines.append("|---|---|---|")
    for a in agents:
        rid = a.get("role_id", "?")
        ident = (a.get("identity") or "").replace("|", "/")[:60]
        scope = ", ".join(a.get("in_scope", []) or [])[:40]
        lines.append("| " + rid + " | " + ident + " | " + scope + " |")
    lines.append("")
    lines.append("## الحواف (" + str(len(edges)) + ")")
    lines.append("")
    if edges:
        lines.append("| from | to |")
        lines.append("|---|---|")
        for e in edges:
            lines.append("| " + e.get("from", "?") + " | " + e.get("to", "?") + " |")
    else:
        lines.append("(لا حواف صريحة)")
    lines.append("")
    lines.append("## التشغيل")
    lines.append("")
    lines.append("```bash")
    lines.append("backbone lint " + args.project)
    lines.append("backbone export " + args.project + " --target langgraph")
    lines.append("backbone run " + args.project)
    lines.append("```")
    lines.append("")

    output = chr(10).join(lines)
    out_path = project_dir / (args.output or "README.md")
    out_path.write_text(output, encoding="utf-8")
    print(f"✅ written to {out_path}")


def cmd_cluster(args):
    """تنسيق موزع: ClusterOrchestrator (mesh + evolve)."""
    from .cluster.orchestrator import ClusterOrchestrator

    node = ClusterOrchestrator(
        node_id=args.node_id,
        role=args.role,
        port=args.port,
    )
    print("🌐 Cluster Node:", args.node_id)
    print("   Role:", args.role)
    print("   Port:", args.port)
    print()

    if not node.start():
        print("❌ فشل بدء العقدة", file=sys.stderr)
        sys.exit(1)

    print("✅ العقدة جاهزة (listening)")
    print()

    try:
        peers = node.discover_peers(timeout=3.0)
        print("🔍 الاكتشاف:", len(peers), "peer(s)")
        for p in peers:
            print("   -", p)

        if getattr(args, "task_project", None):
            # One-shot: assign task to first peer, wait for result
            import json as _json
            from pathlib import Path as _Path
            projects_dir = resolve_projects_dir(getattr(args, "projects_dir", None))
            proj_dir = projects_dir / args.task_project
            if not proj_dir.exists():
                print(f"❌ مشروع غير موجود: {proj_dir}", file=sys.stderr)
                sys.exit(1)
            contract = _json.loads((proj_dir / "contracts.json").read_text(encoding="utf-8"))
            metrics = {}
            if (proj_dir / "metrics.json").exists():
                metrics = _json.loads((proj_dir / "metrics.json").read_text(encoding="utf-8"))
            if not peers:
                print("⚠️  لا peers — تنفيذ محلي")
                from .cluster.protocol import TaskMessage
                task = TaskMessage.new(args.task_project, contract, metrics)
                result = node.execute_task(task)
                print("✅ نتيجة محلية:", result.error or f"{len(result.suggestions)} اقتراحاً")
            else:
                peer = peers[0]
                task_id = node.assign_task(args.task_project, contract, metrics, peer, offline=True)
                print(f"📤 أُرسلت مهمة {task_id[:8]} إلى {peer}")
                results = node.wait_for_results([task_id], timeout=10.0)
                res = results.get(task_id)
                if res:
                    print(f"✅ نتيجة: {len(res.suggestions)} اقتراحاً، {len(res.applied)} مطبقاً")
                else:
                    print("⚠️  timeout — لا نتيجة")
        else:
            print("   (Ctrl+C للإيقاف)")
            while True:
                import time
                time.sleep(1.0)
    except KeyboardInterrupt:
        print("👋 إيقاف...")
    finally:
        node.stop()


def cmd_selfcheck(args):
    """الشفاء الذاتي: فحص + إصلاح (اختياري)."""
    from .self_healing import self_check, self_repair, self_log

    projects_dir = resolve_projects_dir(getattr(args, "projects_dir", None))
    if getattr(args, "all", False):
        if args.project:
            print("note: --all overrides project argument", file=sys.stderr)
        if args.repair:
            print("note: --repair is ignored with --all", file=sys.stderr)
        if not projects_dir.is_dir():
            print("مجلد مشاريع غير موجود: " + str(projects_dir), file=sys.stderr)
            sys.exit(2)
        projects = sorted(p.name for p in projects_dir.iterdir() if p.is_dir())
        if not projects:
            print("لا مشاريع في: " + str(projects_dir), file=sys.stderr)
            sys.exit(2)
        print("selfcheck --all: " + str(len(projects)) + " projects")
        print("   dir: " + str(projects_dir))
        print("")
        passed, failed = [], []
        for name in projects:
            try:
                r = self_check(name, projects_dir)
            except Exception as exc:
                print("   EXC  " + name + "  " + type(exc).__name__ + ": " + str(exc))
                failed.append((name, "exception"))
                continue
            status = "PASS" if r.passed else "FAIL"
            print("   " + status + " " + name + "  (" + str(len(r.checks)) + " checks)")
            if r.passed:
                passed.append(name)
            else:
                failed.append((name, "checks"))
        print("")
        print("=== summary ===")
        print("   passed: " + str(len(passed)) + "/" + str(len(projects)))
        print("   failed: " + str(len(failed)))
        if failed:
            for name, why in failed:
                print("     - " + name + " (" + why + ")")
            sys.exit(1)
        return

    result = self_check(args.project, projects_dir)

    print(f"🌐 self-check: {args.project}")
    print(f"   checks: {len(result.checks)}")

    if result.passed:
        print("   ✅ passed")
        self_log(args.project, result)
        return

    print("   ❌ failed:")
    for f in result.failures:
        print(f"   - {f}")

    if args.repair:
        print("   🔧 attempting self-repair...")
        repair = self_repair(args.project, projects_dir)
        print(f"   repaired: {repair.repaired}")
        for a in repair.actions:
            print(f"   - {a}")
        self_log(args.project, result, repair)
        if repair.repaired:
            print("   ✅ re-running self-check...")
            result2 = self_check(args.project, projects_dir)
            print(f"   passed: {result2.passed}")
            if not result2.passed:
                sys.exit(1)
        else:
            print("")
            print(repair.search_request)
            sys.exit(1)
    else:
        self_log(args.project, result)
        sys.exit(1)


def cmd_sandbox(args):
    from .sandbox import ResourceLimits, SandboxPolicy, run_sandboxed
    projects_dir = resolve_projects_dir(getattr(args, "projects_dir", None))
    project_dir = projects_dir / args.project
    if not project_dir.exists():
        print("مشروع غير موجود: " + str(project_dir), file=sys.stderr)
        sys.exit(2)
    generated = project_dir / "generated_graph.py"
    if not generated.is_file():
        print("لا كود مولَّد: " + str(generated), file=sys.stderr)
        print("   hint: backbone export " + args.project, file=sys.stderr)
        sys.exit(2)
    limits = ResourceLimits(
        cpu_s=args.cpu,
        mem_mb=args.memory,
        timeout_s=args.timeout,
        no_network=args.no_network,
    )
    policy = SandboxPolicy(allow_network=not args.no_network)
    mem_display = "unlimited" if limits.mem_mb is None else str(limits.mem_mb) + "MB"
    print("sandbox: " + args.project)
    print("   limits: cpu=" + str(limits.cpu_s) + "s mem=" + mem_display + " timeout=" + str(limits.timeout_s) + "s")
    print("   no_network: " + str(limits.no_network))
    print("   dry_run: " + str(args.dry_run))
    result = run_sandboxed(generated, limits=limits, policy=policy, dry_run=args.dry_run)
    if result["dry_run"]:
        print("   command: " + " ".join(result["command"]))
        return
    print("   exit_code: " + str(result["exit_code"]))
    if result["stdout"]:
        print("   --- stdout ---")
        print(result["stdout"].rstrip())
    if result["stderr"]:
        print("   --- stderr ---")
        print(result["stderr"].rstrip())
    if result["timed_out"]:
        print("   timed out", file=sys.stderr)
        sys.exit(1)
    if result["exit_code"] != 0:
        sys.exit(1)


def cmd_sync(args):
    from .sync import Manifest, sync_git
    projects_dir = resolve_projects_dir(getattr(args, "projects_dir", None))
    project_dir = projects_dir / args.project
    if not project_dir.exists():
        print("مشروع غير موجود: " + str(project_dir), file=sys.stderr)
        sys.exit(2)
    if args.init:
        m = Manifest.build(project_dir)
        print("manifest (" + str(len(m.entries)) + " contracts):")
        for rel in sorted(m.entries):
            print("   " + m.entries[rel][:12] + ".. " + rel)
        return
    if args.pull:
        action, remote = "pull", args.pull
    elif args.push:
        action, remote = "push", args.push
    else:
        action, remote = "status", None
    if not (project_dir / ".git").exists():
        if action == "status":
            m = Manifest.build(project_dir)
            print("sync: " + args.project + " (local)")
            print("   contracts: " + str(len(m.entries)))
            return
        print(action + " requires git repo: " + str(project_dir), file=sys.stderr)
        sys.exit(2)
    result = sync_git(project_dir, action=action, remote=remote, dry_run=args.dry_run)
    print("sync: " + args.project + " (" + action + ")")
    print("   dry_run: " + str(result.get("dry_run")))
    if not result.get("ok"):
        print("   error: " + str(result.get("error", "unknown")), file=sys.stderr)
        sys.exit(1)
    changes = result.get("changes", [])
    if changes:
        print("   changes (" + str(len(changes)) + "):")
        for c in changes[:20]:
            print("     " + c)
    out = (result.get("stdout") or "").strip()
    if out:
        print(out)
    err = (result.get("stderr") or "").strip()
    if err:
        print(err, file=sys.stderr)


def cmd_search(args):
    """بحث في الوثائق والعقود والكود."""
    from .tools_search import search
    results = search(args.query, max_results=args.max)
    if not results:
        print(f"🔍 لا نتائج لـ: {args.query}")
        sys.exit(1)
    print(f"🔍 {len(results)} نتيجة لـ: {args.query}")
    for f, line_no, line in results:
        print(f"  {f}:{line_no}: {line}")


def cmd_compare(args):
    """مقارنة عقدين (مشروعين)."""
    from .tools_compare import compare
    projects_dir = resolve_projects_dir(getattr(args, "projects_dir", None))
    result = compare(args.project1, args.project2, projects_dir)
    if "error" in result:
        print(f"❌ {result['error']}", file=sys.stderr)
        sys.exit(1)
    print(f"🔍 مقارنة: {result['project1']} ↔ {result['project2']}")
    print()
    print(f"  النمط: {result['pattern'][0]} → {result['pattern'][1]}")
    if result['pattern'][0] != result['pattern'][1]:
        print(f"    ⚠️  pattern changed")
    print()
    print(f"  الوكلاء:")
    print(f"    مشترك: {len(result['agents']['common'])}")
    if result['agents']['added_in_2']:
        print(f"    مضاف في {result['project2']}: {result['agents']['added_in_2']}")
    if result['agents']['removed_in_2']:
        print(f"    محذوف من {result['project2']}: {result['agents']['removed_in_2']}")
    print()
    print(f"  الحواف:")
    print(f"    مشتركة: {len(result['edges']['common'])}")
    if result['edges']['added_in_2']:
        print(f"    مضافة في {result['project2']}: {result['edges']['added_in_2']}")
    if result['edges']['removed_in_2']:
        print(f"    محذوفة من {result['project2']}: {result['edges']['removed_in_2']}")


def cmd_replay(args):
    """إعادة عرض سجل التدقيق (Merkle trail)."""
    from .tools_replay import replay
    audit_dir = Path(getattr(args, "audit_dir", None) or "audit")
    result = replay(args.session_id, audit_dir)
    if "error" in result:
        print(f"❌ {result['error']}", file=sys.stderr)
        sys.exit(1)
    print(f"🎬 إعادة عرض الجلسة: {result['session_id']}")
    print(f"   الملف: {result['path']}")
    print(f"   عدد الأحداث: {result['count']}")
    print(f"   Merkle root: {result['merkle_root'][:16]}...")
    print()
    for i, ev in enumerate(result["events"], 1):
        ts = ev.get("timestamp", "?") if isinstance(ev, dict) else "?"
        action = ev.get("action", "?") if isinstance(ev, dict) else "?"
        print(f"   [{i}] {action} @ {ts}")


def cmd_snapshot(args):
    """إنشاء snapshot checksum لمشروع."""
    from .tools_snapshot import snapshot
    projects_dir = resolve_projects_dir(getattr(args, "projects_dir", None))
    result = snapshot(args.project, projects_dir)
    if "error" in result:
        print(f"❌ {result['error']}", file=sys.stderr)
        sys.exit(1)
    print(f"📸 snapshot: {result['project']}")
    print(f"   الملف: {result['snapshot_file']}")
    print(f"   عدد الملفات: {result['count']}")
    for rel, h in result["checksums"].items():
        print(f"   {rel}: {h[:16]}...")


def cmd_diff(args):
    """مقارنة ملفين نصيين (كود، عقود، snapshots)."""
    from .tools_diff import diff
    result = diff(args.file1, args.file2, context=args.context)
    if "error" in result:
        print(f"❌ {result['error']}", file=sys.stderr)
        sys.exit(1)
    if result["identical"]:
        print(f"✅ الملفان متطابقان: {result['file1']} == {result['file2']}")
        return
    print(f"🔍 diff: {result['file1']} ↔ {result['file2']}")
    print(f"   مضاف: {result['added']} | محذوف: {result['removed']}")
    print()
    for line in result["diff"]:
        print(line)


def cmd_monitor(args):
    """عرض حالة النظام اللحظية (v2.9.0)."""
    import time as _time
    from .monitor import collect, render_text, render_json

    fmt = getattr(args, "format", "text") or "text"

    def _once():
        data = collect()
        if fmt == "json":
            print(render_json(data))
        else:
            print(render_text(data))

    if not getattr(args, "watch", False):
        _once()
        return

    interval = getattr(args, "interval", 3) or 3
    try:
        while True:
            print("\033[2J\033[H", end="")
            _once()
            print(f"\n[watch — كل {interval}ث، Ctrl+C للإيقاف]")
            _time.sleep(interval)
    except KeyboardInterrupt:
        print("\n👋 إيقاف المراقبة")


def cmd_profiler(args):
    """تحليل أداء مشروع عبر 7 مترجمات (v2.9.0)."""
    import json as _json
    from .profiler import profile, render_md, render_json, save, compare
    from .profiler.report import PROFILES_DIR

    project = args.project
    iterations = getattr(args, "iterations", 1) or 1
    fmt = getattr(args, "format", "md") or "md"

    try:
        data = profile(project, iterations=iterations)
    except FileNotFoundError as e:
        print(f"❌ {e}", file=sys.stderr)
        sys.exit(2)
    except Exception as e:
        print(f"❌ خطأ في التحليل: {e}", file=sys.stderr)
        sys.exit(1)

    # وضع المقارنة
    if getattr(args, "compare", False):
        PROFILES_DIR.mkdir(parents=True, exist_ok=True)
        prev = sorted(PROFILES_DIR.glob(f"{project}-*.json"))
        if not prev:
            print(f"ℹ️ لا يوجد بروفايل سابق لـ {project}. شغّل --save أولاً.", file=sys.stderr)
            sys.exit(2)
        older = _json.loads(prev[-1].read_text(encoding="utf-8"))
        print(compare(older, data))
        return

    # وضع الحفظ
    if getattr(args, "save", False):
        path = save(data)
        print(f"✅ محفوظ: {path}")

    if fmt == "json":
        print(render_json(data))
    else:
        print(render_md(data))


def build_parser():
    from .compilers import REGISTRY
    from .templates import TEMPLATES
    parser = argparse.ArgumentParser(
        prog="backbone",
        description="Backbone Agents — Agent Compiler (v4.0)",
    )
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("lint", help="فحص عقد مشروع")
    p.add_argument("project")
    p.add_argument("--lenient", action="store_true")
    p.add_argument("--projects-dir", default=None)
    p.set_defaults(func=cmd_lint)

    p = sub.add_parser("export", help="فحص + توليد كود")
    p.add_argument("project")
    p.add_argument("--target", choices=list(REGISTRY.keys()) or ["langgraph"], default="langgraph")
    p.add_argument("--output-dir", default=None)
    p.add_argument("--force", action="store_true")
    p.add_argument("--tests", action="store_true", help="توليد اختبارات pytest أيضاً")
    p.add_argument("--optimize", action="store_true", help="تطبيق Optimization Passes (DCE + folding)")
    p.add_argument("--projects-dir", default=None)
    p.add_argument("--self-check", action="store_true", default=True, help="Run self-check after export (default)")
    p.add_argument("--no-self-check", dest="self_check", action="store_false", help="Disable self-check")
    p.add_argument("--strict", action="store_true", help="Abort on self-check failure")
    p.set_defaults(func=cmd_export)

    p = sub.add_parser("run", help="فحص + توليد (التنفيذ في v4.4)")
    p.add_argument("project")
    p.add_argument("--target", default="langgraph")
    p.add_argument("--topic", required=False)
    p.add_argument("--force", action="store_true")
    p.add_argument("--projects-dir", default=None)
    p.set_defaults(func=cmd_run)

    p = sub.add_parser("schema", help="طباعة JSON Schema للعقود")
    p.set_defaults(func=cmd_schema)

    p = sub.add_parser("patterns", help="عرض الأنماط")
    p.set_defaults(func=cmd_patterns)

    p = sub.add_parser("projects", help="عرض المشاريع")
    p.add_argument("--projects-dir", default=None)
    p.set_defaults(func=cmd_projects)

    p = sub.add_parser("judge", help="تقييم رد بواسطة Gemini (v4.8)")
    p.add_argument("response", help="الرد المراد تقييمه")
    p.add_argument("--criteria", default="relevance,completeness,clarity",
                   help="معايير مفصولة بفواصل")
    p.add_argument("--trace", action="store_true", help="تتبع OpenTelemetry")
    p.add_argument("--format", choices=["json", "tree"], default="json", help="صيغة trace")
    p.set_defaults(func=cmd_judge)

    p = sub.add_parser("metrics", help="عرض Metrics التجميعية (v4.12)")
    p.add_argument("--reset", action="store_true", help="مسح metrics")
    p.set_defaults(func=cmd_metrics)

    p = sub.add_parser("monitor", help="حالة النظام اللحظية (v2.9.0)")
    p.add_argument("--once", action="store_true", help="مرة واحدة (افتراضي)")
    p.add_argument("--watch", action="store_true", help="تحديث حي")
    p.add_argument("--interval", type=int, default=3, help="ثواني بين التحديثات")
    p.add_argument("--format", choices=["text", "json"], default="text")
    p.set_defaults(func=cmd_monitor)

    p = sub.add_parser("profiler", help="تحليل أداء مشروع عبر 7 مترجمات (v2.9.0)")
    p.add_argument("project", help="اسم المشروع")
    p.add_argument("--iterations", type=int, default=1, help="عدد التكرارات")
    p.add_argument("--format", choices=["md", "json"], default="md")
    p.add_argument("--save", action="store_true", help="حفظ في ~/.backbone/profiles/")
    p.add_argument("--compare", action="store_true", help="مقارنة مع آخر بروفايل محفوظ")
    p.set_defaults(func=cmd_profiler)

    p = sub.add_parser("serve", help="Web UI — خادم HTTP (v4.14)")
    p.add_argument("--host", default="127.0.0.1", help="host")
    p.add_argument("--port", type=int, default=8000, help="port")
    p.set_defaults(func=cmd_serve)

    p = sub.add_parser("mesh", help="شبكة Mesh المحلية (P2P)")
    p.add_argument("--node-id", required=True, help="معرف العقدة")
    p.add_argument("--role", default="scout", help="دور العقدة (scout, command, relay)")
    p.add_argument("--port", type=int, default=9999)
    p.set_defaults(func=cmd_mesh)

    p = sub.add_parser("test", help="توليد اختبارات pytest من العقد")
    p.add_argument("project", help="اسم المشروع")
    p.add_argument("--projects-dir", default=None, help="مسار مجلد المشاريع")
    p.set_defaults(func=cmd_test)

    p = sub.add_parser("optimize", help="تحسين العقد (DCE + folding + dedup)")
    p.add_argument("project", help="اسم المشروع")
    p.add_argument("--projects-dir", default=None, help="مسار مجلد المشاريع")
    p.add_argument("--apply", action="store_true", help="تطبيق على contracts.json")
    p.set_defaults(func=cmd_optimize)

    p = sub.add_parser("visualize", help="عرض العقد (ASCII أو Mermaid)")
    p.add_argument("project", help="اسم المشروع")
    p.add_argument("--projects-dir", default=None, help="مسار مجلد المشاريع")
    p.add_argument("--format", choices=["ascii", "mermaid"], default="ascii", help="صيغة العرض")
    p.add_argument("--output", default=None, help="ملف الحفظ (اختياري)")
    p.set_defaults(func=cmd_visualize)

    p = sub.add_parser("benchmark", help="قياس أداء المترجمات")
    p.add_argument("project", help="اسم المشروع")
    p.add_argument("--projects-dir", default=None, help="مسار مجلد المشاريع")
    p.add_argument("--iterations", type=int, default=3, help="عدد التكرارات")
    p.add_argument("--format", choices=["text", "json"], default="text")
    p.set_defaults(func=cmd_benchmark)

    p = sub.add_parser("doc", help="توليد README.md من العقد")
    p.add_argument("project", help="اسم المشروع")
    p.add_argument("--projects-dir", default=None, help="مسار مجلد المشاريع")
    p.add_argument("--output", default=None, help="اسم ملف الإخراج (افتراضي: README.md)")
    p.set_defaults(func=cmd_doc)

    p = sub.add_parser("cluster", help="تنسيق موزع: mesh + evolve (v1.3)")
    p.add_argument("--node-id", required=True, help="معرف العقدة")
    p.add_argument("--role", default="scout", choices=["command", "scout", "relay"])
    p.add_argument("--port", type=int, default=9999)
    p.add_argument("--task-project", default=None, help="مشروع لتنفيذ evolve (اختياري)")
    p.add_argument("--projects-dir", default=None)
    p.set_defaults(func=cmd_cluster)

    p = sub.add_parser("selfcheck", help="الشفاء الذاتي: فحص + إصلاح (v2.4)")
    p.add_argument("project", nargs="?", help="اسم المشروع (اختياري مع --all)")
    p.add_argument("--all", action="store_true", help="فحص كل المشاريع تحت projects-dir")
    p.add_argument("--projects-dir", default=None)
    p.add_argument("--repair", action="store_true", help="محاولة الإصلاح عند الفشل")
    p.set_defaults(func=cmd_selfcheck)

    p = sub.add_parser("sandbox", help="تشغيل معزول بسقوف موارد (v2.10.0)")
    p.add_argument("project")
    p.add_argument("--timeout", type=int, default=30)
    p.add_argument("--memory", type=int, default=None)
    p.add_argument("--cpu", type=int, default=60)
    p.add_argument("--no-network", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--projects-dir")
    p.set_defaults(func=cmd_sandbox)

    p = sub.add_parser("sync", help="مزامنة العقود محلياً أو عبر git (v2.10.0)")
    p.add_argument("project")
    p.add_argument("--init", action="store_true")
    p.add_argument("--pull", metavar="REMOTE")
    p.add_argument("--push", metavar="REMOTE")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--projects-dir")
    p.set_defaults(func=cmd_sync)


    p = sub.add_parser("search", help="بحث نصي في الوثائق والعقود والكود (v2.6)")
    p.add_argument("query", help="نص البحث")
    p.add_argument("--max", type=int, default=20, help="أقصى عدد نتائج")
    p.set_defaults(func=cmd_search)

    p = sub.add_parser("compare", help="مقارنة عقدين (مشروعين) — v2.6")
    p.add_argument("project1", help="اسم المشروع الأول")
    p.add_argument("project2", help="اسم المشروع الثاني")
    p.add_argument("--projects-dir", default=None)
    p.set_defaults(func=cmd_compare)

    p = sub.add_parser("replay", help="إعادة عرض سجل التدقيق (Merkle trail) — v2.6")
    p.add_argument("session_id", help="معرف الجلسة")
    p.add_argument("--audit-dir", default=None, help="مسار مجلد audit")
    p.set_defaults(func=cmd_replay)

    p = sub.add_parser("snapshot", help="إنشاء snapshot checksum لمشروع — v2.6")
    p.add_argument("project", help="اسم المشروع")
    p.add_argument("--projects-dir", default=None)
    p.set_defaults(func=cmd_snapshot)

    p = sub.add_parser("diff", help="مقارنة ملفين نصيين (كود، عقود) — v2.6")
    p.add_argument("file1", help="الملف الأول")
    p.add_argument("file2", help="الملف الثاني")
    p.add_argument("--context", type=int, default=3, help="عدد أسطر السياق")
    p.set_defaults(func=cmd_diff)

    p = sub.add_parser("evolve", help="تطور العقد: اقتراح تحسينات من metrics (v8.11)")
    p.add_argument("project", help="اسم المشروع")
    p.add_argument("--projects-dir", default=None, help="مسار مجلد المشاريع")
    p.add_argument("--offline", action="store_true", help="heuristics فقط، بدون Gemini")
    p.add_argument("--dry-run", action="store_true", help="عرض فقط، لا كتابة")
    p.add_argument("--apply", action="store_true", help="كتابة contract.evolved.json")
    p.add_argument("--sign", action="store_true", help="توقيع العقد المُطوَّر (Ed25519)")
    p.add_argument("--key", default=None, help="المفتاح الخاص (base64) للتوقيع")
    p.add_argument("--force", action="store_true", help="تجاوز فشل lint")
    p.add_argument("--json", action="store_true", help="إخراج JSON")
    p.set_defaults(func=cmd_evolve)

    p = sub.add_parser("simulate", help="محاكاة ميدانية للعقد (بيانات وهمية)")
    p.add_argument("project", help="اسم المشروع")
    p.add_argument("--scenarios", default=None, help="سيناريوهات (comma-separated)")
    p.add_argument("--projects-dir", default=None)
    p.set_defaults(func=cmd_simulate)

    p = sub.add_parser("transpile", help="ترجمة كود من إطار إلى آخر عبر IR")
    p.add_argument("--from", dest="from_framework", required=True, choices=["langgraph"])
    p.add_argument("--to", dest="to_framework", required=True, choices=["langgraph", "pydantic_ai", "crewai", "autogen", "edge", "llamaindex", "smolagents"])
    p.add_argument("input", help="مسار الملف المصدر")
    p.add_argument("--output", default=None)
    p.set_defaults(func=cmd_transpile)

    p = sub.add_parser("domain", help="توليد عقد مجال من وصف نصي (Gemini)")
    p.add_argument("create", nargs="?", default="create", help="(افتراضي: create)")
    p.add_argument("--name", required=True, help="اسم المشروع")
    p.add_argument("--description", "--desc", dest="description", required=True, help="وصف المجال")
    p.add_argument("--pattern", default="sequential", choices=["router", "sequential", "debate"])
    p.add_argument("--projects-dir", default=None)
    p.set_defaults(func=cmd_domain)

    p = sub.add_parser("audit", help="تدقيق جنائي (Merkle Audit Trail)")
    p.add_argument("--session-id", required=True)
    p.add_argument("--verify-integrity", action="store_true")
    p.set_defaults(func=cmd_audit)

    p = sub.add_parser("seal", help="ختم صارم (عقد + كود)")
    p.add_argument("target", help="مسار الملف")
    p.add_argument("--private-key", default=None)
    p.set_defaults(func=cmd_seal)

    p = sub.add_parser("sign", help="توقيع عقد (Ed25519)")
    p.add_argument("contract", help="مسار contracts.json")
    p.add_argument("--private-key", default=None)
    p.set_defaults(func=cmd_sign)

    p = sub.add_parser("verify", help="التحقق من توقيع عقد")
    p.add_argument("contract", help="مسار contracts.json")
    p.add_argument("--public-key", default=None)
    p.set_defaults(func=cmd_verify)

    p = sub.add_parser("status", help="حالة النظام")
    p.add_argument("--projects-dir", default=None)
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("init", help="إنشاء مشروع جديد من قالب")
    p.add_argument("name")
    p.add_argument("--template", choices=list(TEMPLATES), default="router")
    p.add_argument("--projects-dir", default=None)
    p.set_defaults(func=cmd_init)

    # decompile (v6.1)
    p = sub.add_parser("decompile", help="استخراج عقد من كود مولّد (v6.1)")
    p.add_argument("source", help="ملف Python (كود مولّد من Backbone)")
    p.add_argument("--framework", default="langgraph", choices=["langgraph"])
    p.add_argument("--output", "-o", default=None, help="ملف الحفظ (JSON)")
    p.set_defaults(func=cmd_decompile)

    # ─── الجدولة (schedule) ───
    p_sched = sub.add_parser("schedule", help="الجدولة — استيقاظ تلقائي")
    sched_sub = p_sched.add_subparsers(dest="schedule_action", required=True)

    p_set = sched_sub.add_parser("set", help="إضافة جدول")
    p_set.add_argument("--type", choices=["daily", "interval", "on_boot"], default="daily")
    p_set.add_argument("--at", help="HH:MM للجدول اليومي")
    p_set.add_argument("--interval-seconds", type=int, default=0)
    p_set.add_argument("--task", required=True, help="المهمة (selfcheck)")
    p_set.set_defaults(func=cmd_schedule)

    p_list = sched_sub.add_parser("list", help="عرض الجداول")
    p_list.set_defaults(func=cmd_schedule)

    p_rm = sched_sub.add_parser("remove", help="حذف جدول")
    p_rm.add_argument("entry_id")
    p_rm.set_defaults(func=cmd_schedule)

    p_run = sched_sub.add_parser("run", help="تشغيل الجداول المستحقة")
    p_run.set_defaults(func=cmd_schedule)

    # ─── العقل المركزي (brain) ───
    p_brain = sub.add_parser("brain", help="العقل المركزي — نص حر → أداة")
    p_brain.add_argument("text", help="النص الحر (مثال: حلّل هذه الصورة)")
    p_brain.set_defaults(func=cmd_brain)

    # ─── Zeroization (zeroize) ───
    p_zero = sub.add_parser("zeroize", help="مسح آمن لملف (DoD 5220.22-M)")
    p_zero.add_argument("file", help="مسار الملف")
    p_zero.add_argument("--passes", type=int, default=3, help="عدد التمريرات (افتراضي 3)")
    p_zero.add_argument("--confirm", action="store_true", help="تأكيد المسح")
    p_zero.set_defaults(func=cmd_zeroize)

    return parser


def main(argv=None):
    from dotenv import load_dotenv
    load_dotenv()
    parser = build_parser()
    args = parser.parse_args(argv)

    # Check if command is async (Wave 22)
    import inspect
    if inspect.iscoroutinefunction(args.func):
        try:
            from .async_runtime import run_async
        except ModuleNotFoundError:
            import asyncio
            sig = inspect.signature(args.func)
            params = [
                p for p in sig.parameters.values()
                if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)
            ]
            if len(params) == 0:
                asyncio.run(args.func())
            else:
                asyncio.run(args.func(args))
        else:
            run_async(args.func, args)
    else:
        args.func(args)


if __name__ == "__main__":
    main()
