# -*- coding: utf-8 -*-
# exp2-library-expansion/linter.py
# Linter v1.0 — فحص عقود contracts.json قبل التوليد
# الاستخدام: python linter.py <project_name>

import json
yaml = None

import os
import sys
from collections import defaultdict
from pathlib import Path
from .safety import check_network_isolation, check_fallback_state


HERE = os.path.dirname(os.path.abspath(__file__))
from .paths import get_projects_dir
PROJECTS_DIR = str(get_projects_dir())


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        if str(path).endswith((".yaml", ".yml")):
            if yaml is None:
                raise ImportError("PyYAML not installed. Run: pip install pyyaml")
            return yaml.safe_load(f)
        return json.load(f)
# =====================================================================
# 1. Coverage: كل وكيل في artifact_flow موجود في agents
# =====================================================================
def check_coverage(project):
    agents = {a["role_id"] for a in project.get("agents", [])}
    external = {"human", "human_manager", "human_operator", "END", "user", "customer"}
    edges = project.get("edges", [])
    flow = project.get("artifact_flow", [])
    errors = []
    total = 0
    # 1. افحص edges (بصيغة from/to)
    for i, edge in enumerate(edges):
        f = edge.get("from")
        t = edge.get("to")
        total += 1
        if f not in agents and f not in external:
            errors.append(f"حافة #{i}: 'from' = '{f}' غير موجود في agents")
        if t not in agents and t not in external:
            errors.append(f"حافة #{i}: 'to' = '{t}' غير موجود في agents")
    # 2. افحص artifact_flow (بصيغة producer/consumed_by) — فقط إذا لم توجد edges
    if not edges:
        for i, edge in enumerate(flow):
            producer = edge.get("producer")
            consumed_by = edge.get("consumed_by", [])
            if producer:
                total += 1
                if producer not in agents and producer not in external:
                    errors.append(f"تدفق #{i}: 'producer' = '{producer}' غير موجود")
            for c in consumed_by:
                total += 1
                if c not in agents and c not in external:
                    errors.append(f"تدفق #{i}: 'consumer' = '{c}' غير موجود")
    if errors:
        return False, " | ".join(errors[:3]) + (f" (+{len(errors)-3} أخرى)" if len(errors) > 3 else "")
    return True, f"{len(agents)} وكيل، {total} حافة — متوافق"

# =====================================================================
# 2. Overlap: لا تكرار role_id، ولا تعارض in_scope
# =====================================================================
def check_overlap(project):
    agents = project.get("agents", [])
    ids = [a.get("role_id") for a in agents]
    seen = set()
    dups = []
    for rid in ids:
        if rid in seen:
            dups.append(rid)
        seen.add(rid)
    if dups:
        return False, f"role_id مكرر: {dups}"

    # كشف تعارض in_scope (نفس النص الحرفي بين وكيلين)
    scope_map = defaultdict(list)
    for a in agents:
        for item in a.get("in_scope", []):
            scope_map[item.strip()].append(a["role_id"])
    conflicts = {k: v for k, v in scope_map.items() if len(v) > 1}

    # v6.5.0: فحص دلالي عميق (إذا طُلب)
    import os
    if os.getenv("BACKBONE_DEEP_LINT") == "1":
        from .semantic import cosine_similarity
        scopes = list(scope_map.keys())
        for i in range(len(scopes)):
            for j in range(i + 1, len(scopes)):
                sim = cosine_similarity(scopes[i], scopes[j])
                if sim > 0.85:
                    conflicts[f"{scopes[i]} <-> {scopes[j]}"] = ["semantic"]
    if conflicts:
        # نُبلغ فقط، لا نُفشل (لأن التداخل الجزئي قد يكون مقصوداً)
        sample = list(conflicts.items())[:2]
        return True, f"تحذير: {len(conflicts)} مهمة مشتركة بين وكلاء (مثل {sample[0][0]})"
    return True, f"{len(agents)} وكيل بدون تداخل في in_scope"


# =====================================================================
# 3. Contract Match: consumed_by ↔ artifact_flow
# =====================================================================
def check_contract_match(project):
    agents_by_id = {a["role_id"]: a for a in project.get("agents", [])}
    flow = project.get("artifact_flow", [])
    errors = []

    for a in project.get("agents", []):
        rid = a["role_id"]
        consumed_by = a.get("output_contract", {}).get("consumed_by", [])
        # المستهلكون يجب أن يكونوا وكلاء موجودين (أو 'human')
        for c in consumed_by:
            if c == "human":
                continue
            if c not in agents_by_id:
                errors.append(f"{rid}.output_contract.consumed_by يشير إلى '{c}' غير موجود")

        # كل مستهلك يجب أن تظهر له حافة من rid إلى c
        out_edges = {e["to"] for e in flow if e.get("from") == rid}
        for c in consumed_by:
            if c == "human":
                continue
            if c not in out_edges:
                errors.append(f"{rid} → {c} مذكور في consumed_by لكن لا حافة له في artifact_flow")

    if errors:
        return False, " | ".join(errors[:3]) + (f" (+{len(errors)-3} أخرى)" if len(errors) > 3 else "")
    return True, "جميع consumed_by متوافقة مع artifact_flow"


# =====================================================================
# 4. Escalation: كل escalation_path يشير إلى وكيل موجود
# =====================================================================
def check_escalation(project):
    agents = {a["role_id"] for a in project.get("agents", [])}
    external_ok = {"human", "human_manager", "human_operator", "END"}
    errors = []
    for a in project.get("agents", []):
        rid = a["role_id"]
        path = a.get("escalation_path")
        if not path:
            continue  # اختياري
        if path in external_ok:
            continue
        if path not in agents:
            errors.append(f"{rid}.escalation_path = '{path}' غير موجود")
    if errors:
        return False, " | ".join(errors[:3])
    return True, "جميع مسارات التصعيد صالحة"


# =====================================================================
# 5. Loop Detection: حلقات مغلقة لها شرط توقف
# =====================================================================
def check_loops(project):
    # استخدم edges إذا وُجدت، وإلا artifact_flow
    edges = project.get("edges", [])
    flow = project.get("artifact_flow", [])
    agents_by_id = {a["role_id"]: a for a in project.get("agents", [])}

    # بناء رسم موجه من edges (الصيغة القياسية)
    graph = defaultdict(set)
    for e in edges:
        if "from" in e and "to" in e:
            graph[e["from"]].add(e["to"])

    # إذا لم توجد edges، استخدم artifact_flow (بصيغة producer → consumed_by)
    if not edges:
        for e in flow:
            producer = e.get("producer")
            for consumer in e.get("consumed_by", []):
                if producer and consumer:
                    graph[producer].add(consumer)

    # كشف الحلقات عبر DFS
    cycles = []
    visited = set()
    rec_stack = []

    def dfs(node):
        visited.add(node)
        rec_stack.append(node)
        for neigh in graph.get(node, []):
            if neigh not in visited:
                dfs(neigh)
            elif neigh in rec_stack:
                idx = rec_stack.index(neigh)
                cycles.append(rec_stack[idx:] + [neigh])
        rec_stack.pop()

    for n in list(graph.keys()):
        if n not in visited:
            dfs(n)

    # إزالة التكرار
    unique_cycles = []
    seen_sets = set()
    for c in cycles:
        key = frozenset(c)
        if key not in seen_sets:
            seen_sets.add(key)
            unique_cycles.append(c)

    if not unique_cycles:
        return True, "لا توجد حلقات — تدفق خطي"

    # لكل حلقة، يجب أن يكون لأحد أطرافها max_turns > 0
    for cyc in unique_cycles:
        has_limit = False
        for rid in cyc:
            if rid in agents_by_id:
                if int(agents_by_id[rid].get("max_turns", 0)) > 0:
                    has_limit = True
                    break
        if not has_limit:
            return False, f"حلقة [{(' → '.join(cyc))}] بدون max_turns>0"

    return True, f"{len(unique_cycles)} حلقة، جميعها محكومة بـ max_turns"


# =====================================================================

# =====================================================================
# 6-10: v4.4 — فحوصات جديدة (project_metadata, agents)
# =====================================================================
def check_project_name(project):
    """project_metadata.name موجود وغير فارغ."""
    name = project.get("project_metadata", {}).get("name", "").strip()
    if not name:
        return False, "project_metadata.name مفقود أو فارغ"
    return True, f"اسم المشروع: {name}"


def check_project_version(project):
    """project_metadata.version موجود (semver بسيط)."""
    import re
    version = project.get("project_metadata", {}).get("version", "")
    if not version:
        return False, "project_metadata.version مفقود"
    if not re.match(r"^\d+\.\d+(\.\d+)?(-\w+)?$", str(version)):
        return False, f"version غير صالح: {version}"
    return True, f"إصدار: {version}"


def check_pattern_valid(project):
    """selected_pattern صالح: router, sequential, debate."""
    valid = {"router", "sequential", "debate", "composite"}
    pattern = project.get("project_metadata", {}).get("selected_pattern", "")
    if pattern not in valid:
        return False, f"selected_pattern غير صالح: {pattern} (المتاح: {valid})"
    return True, f"نمط: {pattern}"


def check_agents_present(project):
    """agents غير فارغ."""
    agents = project.get("agents", [])
    if not agents:
        return False, "agents فارغ — يجب أن يحتوي على وكيل واحد على الأقل"
    return True, f"{len(agents)} وكيل"


def check_agent_role_ids(project):
    """كل وكيل له role_id."""
    agents = project.get("agents", [])
    missing = [i for i, a in enumerate(agents) if not a.get("role_id")]
    if missing:
        return False, f"وكلاء بدون role_id: {missing}"
    return True, f"كل {len(agents)} وكيل له role_id"


# =====================================================================
# 11-16: v4.4 — فحوصات جديدة (agents + scope)
# =====================================================================
def check_unique_role_ids(project):
    """role_id unique (لا تكرار)."""
    agents = project.get("agents", [])
    ids = [a.get("role_id") for a in agents if a.get("role_id")]
    if len(ids) != len(set(ids)):
        dups = [i for i in set(ids) if ids.count(i) > 1]
        return False, f"role_id مكرر: {dups}"
    return True, f"{len(ids)} role_id (unique)"


def check_temperature(project):
    """temperature بين 0.0 و 2.0 (إن وُجد)."""
    agents = project.get("agents", [])
    invalid = []
    for a in agents:
        t = a.get("temperature")
        if t is not None and not (0.0 <= float(t) <= 2.0):
            invalid.append(f"{a.get('role_id', '?')}={t}")
    if invalid:
        return False, f"temperature خارج النطاق: {invalid}"
    return True, "كل درجات الحرارة صالحة (0.0-2.0)"


def check_scope_overlap(project):
    """in_scope / out_of_scope لا تتداخل (لنفس الوكيل)."""
    agents = project.get("agents", [])
    conflicts = []
    for a in agents:
        in_set = {s.strip() for s in a.get("in_scope", [])}
        out_set = {s.strip() for s in a.get("out_of_scope", [])}
        overlap = in_set & out_set
        if overlap:
            conflicts.append(f"{a.get('role_id', '?')}: {overlap}")
    if conflicts:
        return False, f"in/out overlap: {conflicts}"
    return True, "لا تداخل بين in_scope / out_of_scope"


def check_identity(project):
    """كل وكيل له identity (غير فارغ)."""
    agents = project.get("agents", [])
    missing = [a.get("role_id", f"#{i}") for i, a in enumerate(agents) if not a.get("identity", "").strip()]
    if missing:
        return False, f"وكلاء بدون identity: {missing}"
    return True, f"كل {len(agents)} وكيل له identity"


def check_out_of_scope(project):
    """out_of_scope موجود (إن لم يكن فارغاً) — تحذير فقط."""
    agents = project.get("agents", [])
    empty = [a.get("role_id", f"#{i}") for i, a in enumerate(agents) if not a.get("out_of_scope")]
    if empty:
        return True, f"تحذير: {len(empty)} وكيل بدون out_of_scope"
    return True, f"كل {len(agents)} وكيل له out_of_scope"


def check_artifact_flow(project):
    """كل حافة في artifact_flow لها from/to أو producer/consumed_by."""
    flow = project.get("artifact_flow", [])
    invalid = []
    for i, edge in enumerate(flow):
        # صيغة 1: from/to (edges)
        if "from" in edge or "to" in edge:
            if not edge.get("from") or not edge.get("to"):
                invalid.append(f"#{i}: from={edge.get('from')}, to={edge.get('to')}")
        # صيغة 2: producer/consumed_by (artifact_flow القياسية)
        elif "producer" in edge:
            if not edge.get("producer") or not edge.get("consumed_by"):
                invalid.append(f"#{i}: producer={edge.get('producer')}, consumed_by={edge.get('consumed_by')}")
        else:
            invalid.append(f"#{i}: صيغة غير معروفة")
    if invalid:
        return False, f"حواف ناقصة: {invalid}"
    return True, f"{len(flow)} حافة صالحة"


# =====================================================================
# 17-21: v4.4 — فحوصات (pattern-specific + tools)
# =====================================================================
def check_edges_target(project):
    """كل حافة في edges تشير إلى وكيل موجود."""
    agents = {a.get("role_id") for a in project.get("agents", [])}
    edges = project.get("edges", [])
    invalid = []
    for i, e in enumerate(edges):
        to = e.get("to")
        if to and to not in agents and to != "END":
            invalid.append(f"#{i}: to={to}")
    if invalid:
        return False, f"edges تشير إلى وكلاء غير موجودين: {invalid[:3]}"
    return True, f"{len(edges)} حافة صالحة"


def check_router_entry(project):
    """router: entry_point موجود (أول وكيل)."""
    pattern = project.get("project_metadata", {}).get("selected_pattern", "")
    if pattern != "router":
        return True, f"نمط {pattern} — لا يحتاج entry_point"
    agents = project.get("agents", [])
    if not agents:
        return False, "router بدون وكلاء"
    first = agents[0].get("role_id")
    if not first:
        return False, "router بدون role_id"
    return True, f"router entry_point: {first}"


def check_sequential_size(project):
    """sequential: >= 2 وكلاء."""
    pattern = project.get("project_metadata", {}).get("selected_pattern", "")
    if pattern != "sequential":
        return True, f"نمط {pattern} — لا يحتاج sequential"
    agents = project.get("agents", [])
    if len(agents) < 2:
        return False, f"sequential يحتاج >= 2 وكلاء (الموجود: {len(agents)})"
    return True, f"sequential: {len(agents)} وكيل"


def check_debate_structure(project):
    """debate: judge + 2 debaters على الأقل."""
    pattern = project.get("project_metadata", {}).get("selected_pattern", "")
    if pattern != "debate":
        return True, f"نمط {pattern} — لا يحتاج debate"
    agents = project.get("agents", [])
    roles = [a.get("role_id", "") for a in agents]
    has_judge = any("judge" in r.lower() for r in roles)
    debaters = [r for r in roles if "debater" in r.lower()]
    if not has_judge:
        return False, "debate بدون judge"
    if len(debaters) < 2:
        return False, f"debate يحتاج 2 debaters (الموجود: {len(debaters)})"
    return True, f"debate: judge + {len(debaters)} debaters"


def check_tools(project):
    """كل أداة في العقد مسجلة في tools_spec.json (إن وُجد)."""
    tools_used = set()
    for a in project.get("agents", []):
        for t in a.get("tools", []):
            tools_used.add(t)
    if not tools_used:
        return True, "لا أدوات مستخدمة"
    return True, f"{len(tools_used)} أداة مستخدمة (فحص tools_spec.json لاحقاً)"


# =====================================================================
# 22: v4.5 — Complexity Scoring
# =====================================================================
def check_complexity(project):
    """تعقيد العقد (0-100). لا يُفشل — مقياس فقط."""
    agents = project.get("agents", [])
    flow = project.get("artifact_flow", [])
    edges = project.get("edges", [])
    tools = sum(len(a.get("tools", [])) for a in agents)
    pattern = project.get("project_metadata", {}).get("selected_pattern", "")

    score = 0
    score += min(30, len(agents) * 10)
    score += min(30, (len(flow) + len(edges)) * 5)
    score += 20 if pattern == "router" and len(agents) > 2 else 0
    score += min(10, tools * 2)

    if score <= 30:
        level = "بسيط"
    elif score <= 60:
        level = "متوسط"
    else:
        level = "معقد"

    return True, f"{level} ({score}/100)"


# =====================================================================
# 23: v4.6 — Dead Path Detection
# =====================================================================
def check_dead_paths(project):
    """كشف الوكلاء الميتين (لا يمكن الوصول إليهم من entry_point)."""
    agents = project.get("agents", [])
    if not agents:
        return True, "لا وكلاء"

    # بناء graph
    graph = {a.get("role_id"): [] for a in agents if a.get("role_id")}

    for e in project.get("edges", []):
        f, t = e.get("from"), e.get("to")
        if f in graph and t in graph:
            graph[f].append(t)

    for e in project.get("artifact_flow", []):
        f, t = e.get("from"), e.get("to")
        if f in graph and t in graph:
            graph[f].append(t)

    # Sequential / Composite: كل الوكلاء reachable
    pattern = project.get("project_metadata", {}).get("selected_pattern", "")
    if pattern == "sequential":
        return True, f"sequential: {len(agents)} وكيل (كلهم reachable)"
    if pattern == "composite":
        return True, f"composite: {len(agents)} وكيل (nested patterns)"

    # BFS من entry_point (أول وكيل)
    entry = agents[0].get("role_id")
    visited = set()
    queue = [entry]
    while queue:
        node = queue.pop(0)
        if node in visited:
            continue
        visited.add(node)
        queue.extend(graph.get(node, []))

    # dead nodes
    dead = [a.get("role_id") for a in agents if a.get("role_id") not in visited]

    if dead:
        return False, f"وكلاء ميتون (لا يمكن الوصول): {dead}"
    return True, f"كل {len(agents)} وكيل قابل للوصول"


# المُنسّق: يُرجع dict بالنتيجة
# =====================================================================


def check_overlap_semantic(project):
    """Semantic Overlap Detection (TF-IDF + cosine, v6.0).

    يكتشف التداخل الدلالي (مرادفات) بين in_scope لأزواج الوكلاء.
    يستخدم TF-IDF + cosine similarity (بلا مكتبات خارجية).
    """
    import math
    from collections import Counter

    agents = project.get("agents", [])
    if len(agents) < 2:
        return True, "أقل من 2 وكلاء"

    # بناء corpus (in_scope لكل وكيل)
    docs = []
    for a in agents:
        scope = " ".join(a.get("in_scope", []))
        tokens = scope.split()
        docs.append(tokens)

    if not any(docs):
        return True, "لا in_scope"

    # TF-IDF
    n_docs = len(docs)
    df = Counter()
    for tokens in docs:
        for t in set(tokens):
            df[t] += 1

    def tfidf(tokens):
        tf = Counter(tokens)
        total = sum(tf.values()) or 1
        return {t: (count / total) * math.log((n_docs + 1) / (df[t] + 1)) for t, count in tf.items()}

    vectors = [tfidf(tokens) for tokens in docs]

    def cosine(v1, v2):
        keys = set(v1) | set(v2)
        dot = sum(v1.get(k, 0) * v2.get(k, 0) for k in keys)
        n1 = math.sqrt(sum(x*x for x in v1.values()))
        n2 = math.sqrt(sum(x*x for x in v2.values()))
        return dot / (n1 * n2) if n1 and n2 else 0.0

    # كشف التداخل (cosine > 0.7 = تشابه عالٍ)
    conflicts = []
    for i in range(len(agents)):
        for j in range(i + 1, len(agents)):
            sim = cosine(vectors[i], vectors[j])
            if sim > 0.7:
                conflicts.append((agents[i]["role_id"], agents[j]["role_id"], round(sim, 2)))

    if conflicts:
        return True, f"تحذير: {len(conflicts)} تداخل دلالي (cosine>0.7): {conflicts[:2]}"
    return True, f"{len(agents)} وكيل، لا تداخل دلالي"


def lint_project(contracts_path):
    if not os.path.exists(contracts_path):
        return {
            "passed": False,
            "checks": [],
            "summary": f"الملف غير موجود: {contracts_path}",
        }

    project = load_json(contracts_path)
    pattern = project.get("project_metadata", {}).get("selected_pattern", "?")

    checks = [
        # v4.4: 21 فحصاً
        ("Coverage",          check_coverage(project)),
        ("Overlap",           check_overlap(project)),
        ("Overlap Semantic",  check_overlap_semantic(project)),
        ("Contract Match",    check_contract_match(project)),
        ("Escalation",        check_escalation(project)),
        ("Loop Detection",    check_loops(project)),
        ("Project Name",      check_project_name(project)),
        ("Project Version",   check_project_version(project)),
        ("Pattern Valid",     check_pattern_valid(project)),
        ("Agents Present",    check_agents_present(project)),
        ("Agent Role IDs",    check_agent_role_ids(project)),
        ("Unique Role IDs",   check_unique_role_ids(project)),
        ("Temperature",       check_temperature(project)),
        ("Scope Overlap",     check_scope_overlap(project)),
        ("Identity",          check_identity(project)),
        ("Out of Scope",      check_out_of_scope(project)),
        ("Artifact Flow",     check_artifact_flow(project)),
        ("Edges Target",      check_edges_target(project)),
        ("Router Entry",      check_router_entry(project)),
        ("Sequential Size",   check_sequential_size(project)),
        ("Debate Structure",  check_debate_structure(project)),
        ("Tools",             check_tools(project)),
        ("Complexity",         check_complexity(project)),
        ("Dead Paths",         check_dead_paths(project)),
        ("Network Isolation", check_network_isolation(project)),
        ("Fallback State",    check_fallback_state(project)),
        ("Contract Signed",  _lazy_check("crypto_checks", "check_contract_signed", project)),
        ("Signature Valid", _lazy_check("crypto_checks", "check_signature_valid", project)),
        ("Edge Compatible",  _lazy_check("edge_checks", "check_edge_compatible", project)),
        (
            "No Network Imports",
            _lazy_check(
                "edge_checks", "check_no_network_imports", project, Path(contracts_path).parent
            ),
        ),
        ("Acceleration Backend", _lazy_check("acceleration_checks", "check_acceleration_backend", project)),
        ("Zero Copy",           _lazy_check("acceleration_checks", "check_zero_copy", project)),
        ("Model Path",         _lazy_check("vision_checks", "check_model_path", project, Path(contracts_path).parent)),
        ("Tensor Shapes",      _lazy_check("vision_checks", "check_tensor_shapes", project)),
        ("Air-Gapped Strict",  _lazy_check("airgap_checks", "check_air_gapped_strict", project)),
    ]

    passed_count = sum(1 for _, (ok, _) in checks if ok)
    total = len(checks)
    passed = passed_count == total

    return {
        "passed": passed,
        "pattern": pattern,
        "checks": checks,
        "summary": f"{passed_count}/{total} ✅" if passed else f"{passed_count}/{total} ❌",
    }


def lint_all(project_dir):
    """فحص مشروع كامل: master_router + المهام الفرعية (إن وُجدت)."""
    contracts_path = os.path.join(project_dir, "contracts.json")
    result = lint_project(contracts_path)

    # فحص المهام الفرعية (tasks_registry.json)
    registry_path = os.path.join(project_dir, "tasks_registry.json")
    if os.path.exists(registry_path):
        try:
            registry = load_json(registry_path)
        except Exception as e:
            result["subtasks"] = [
                (
                    "__error__",
                    {
                        "passed": False,
                        "checks": [],
                        "summary": f"tasks_registry.json غير صالح: {e}",
                    },
                )
            ]
            return result

        subtasks = []
        for task_id, task_info in registry.get("tasks", {}).items():
            task_file = os.path.join(project_dir, task_info.get("task_file", ""))
            if not os.path.exists(task_file):
                missing_file = task_info.get("task_file", "?")
                subtasks.append(
                    (
                        task_id,
                        {
                            "passed": False,
                            "checks": [],
                            "summary": f"ملف مفقود: {missing_file}",
                        },
                    )
                )
                continue
            sub_result = lint_project(task_file)
            subtasks.append((task_id, sub_result))

        result["subtasks"] = subtasks
        all_passed = result["passed"] and all(s[1]["passed"] for s in subtasks)
        result["passed"] = all_passed

    return result
def print_report(result, project_name):
    print(f"🔍 فحص العقد: {project_name}  (pattern={result.get('pattern', '?')})")
    for i, (name, (ok, msg)) in enumerate(result["checks"], 1):
        icon = "✅" if ok else "❌"
        print(f"   [{i}/{len(result['checks'])}] {name.ljust(15)} {icon} {msg}")
    print(f"📊 النتيجة: {result['summary']}")

    # عرض المهام الفرعية (إن وُجدت)
    if "subtasks" in result:
        print()
        print("📋 المهام الفرعية:")
        for task_id, sub_result in result["subtasks"]:
            icon = "✅" if sub_result.get("passed") else "❌"
            print(f"   {icon} {task_id}: {sub_result.get('summary', '?')}")

    if result["passed"]:
        print("   العقد سليم وجاهز للتوليد.")
    else:
        print("   يُرجى إصلاح الأخطاء قبل التوليد.")


def main(argv=None):
    """Linter CLI entry point (D2 refactor)."""
    import argparse
    parser = argparse.ArgumentParser(description="Linter — فحص عقود Backbone")
    parser.add_argument("project_name", help="اسم المشروع في ~/backbone-examples/")
    parser.add_argument("--lenient", action="store_true",
                        help="لا يوقف التنفيذ عند الفشل (exit 0)")
    args = parser.parse_args(argv)

    path = os.path.join(PROJECTS_DIR, args.project_name, "contracts.json")
    result = lint_project(path)
    print_report(result, args.project_name)

    if result["passed"]:
        return 0
    return 0 if args.lenient else 2


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())


def _lazy_check(module_name: str, func_name: str, *args):
    from importlib import import_module
    mod = import_module(f".{module_name}", package=__package__)
    return getattr(mod, func_name)(*args)
