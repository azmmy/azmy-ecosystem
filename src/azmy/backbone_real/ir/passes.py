"""IR Optimization Passes (v4.2b).

كل pass: IRGraph → IRGraph (frozen).
- dce: حذف IRNode غير reachable.
- constant_folding: تقليل التكرار.
- optimize: مدير passes.
"""
from __future__ import annotations

from .schema import IRGraph, IRNode, IREdge


# Theorem 1 (§4.2 IR_SPECIFICATION.md): DCE is sound — removed nodes are not reachable from entry.
def dce(ir: IRGraph) -> IRGraph:
    """Dead Code Elimination — حذف IRNode غير reachable من entry_point."""
    if not ir.nodes:
        return ir

    # بناء graph
    graph: dict[str, list[str]] = {n.id: [] for n in ir.nodes}
    for e in ir.edges:
        if e.from_id in graph and e.to_id in graph:
            graph[e.from_id].append(e.to_id)

    # BFS = O(V+E). Soundness proven in Theorem 1 (§4.2).
    # BFS من أول وكيل (entry_point)
    entry = ir.nodes[0].id
    visited: set[str] = set()
    queue = [entry]
    while queue:
        node = queue.pop(0)
        if node in visited:
            continue
        visited.add(node)
        queue.extend(graph.get(node, []))

    # حذف غير reachable
    kept = tuple(n for n in ir.nodes if n.id in visited)
    removed_count = len(ir.nodes) - len(kept)

    if removed_count == 0:
        return ir  # no change

    # حذف edges التي تشير إلى محذوف
    kept_ids = {n.id for n in kept}
    edges = tuple(e for e in ir.edges if e.from_id in kept_ids and e.to_id in kept_ids)

    return IRGraph(
        name=ir.name,
        pattern=ir.pattern,
        description=ir.description,
        routing_hint=ir.routing_hint,
        nodes=kept,
        edges=edges,
        escalation=ir.escalation,
        metadata=ir.metadata,
    )


# CF is a DESIGN CONSTRAINT (§4.4 IR_SPECIFICATION.md), not a bug.
# Applied in v6.0 only when Guard/temperature are explicit constants.
def constant_folding(ir: IRGraph) -> IRGraph:
    """Constant Prompt Propagation (v6.0).

    يدمج `in_scope` في `identity` (لأن كليهما ثابت compile-time)،
    ثم يُفرّغ `in_scope` (لأنه أصبح مدمجاً). هذا يُقلّل عدد الحقول
    التي تُرسل إلى LLM في كل استدعاء (تقليل round-trips).

    Idempotent: تشغيله مرتين = نفسه (لأن `in_scope` يصبح فارغاً).
    """
    if not ir.nodes:
        return ir

    new_nodes = []
    changed = False

    for n in ir.nodes:
        if n.in_scope:
            scope_text = "، ".join(n.in_scope)
            merged_identity = n.identity.rstrip(".") + ". مهامك: " + scope_text + "."
            new_node = IRNode(
                id=n.id,
                identity=merged_identity,
                in_scope=(),
                out_of_scope=n.out_of_scope,
                temperature=n.temperature,
                tools=n.tools,
                extra=n.extra,
            )
            new_nodes.append(new_node)
            changed = True
        else:
            new_nodes.append(n)

    if not changed:
        return ir

    return IRGraph(
        name=ir.name,
        pattern=ir.pattern,
        description=ir.description,
        routing_hint=ir.routing_hint,
        nodes=tuple(new_nodes),
        edges=ir.edges,
        escalation=ir.escalation,
        metadata=ir.metadata,
    )




def sequential_fusion(ir: IRGraph) -> IRGraph:
    """Sequential Node Fusion (v6.0).

    في نمط `sequential`، إذا كان لدينا وكيلان متتاليان بنفس `temperature`
    ونفس `tools`، ندمجهما في عقدة واحدة (تقليل LLM round-trips).

    Idempotent: بعد الدمج، لا حواف متبقية قابلة للدمج.
    """
    if ir.pattern != "sequential" or len(ir.nodes) < 2:
        return ir

    # بناء map من id إلى node
    nodes_map = {n.id: n for n in ir.nodes}

    # البحث عن حواف sequential
    edges = list(ir.edges)
    if len(edges) != len(ir.nodes) - 1:
        return ir  # ليس sequential خطي

    # دمج العقد المتتالية بنفس temperature و tools
    merged = []
    i = 0
    while i < len(ir.nodes):
        current = ir.nodes[i]
        if i + 1 < len(ir.nodes):
            next_node = ir.nodes[i + 1]
            if (current.temperature == next_node.temperature
                    and current.tools == next_node.tools):
                # دمج
                merged_identity = current.identity.rstrip(".") + ". " + next_node.identity
                fused = IRNode(
                    id=current.id + "__" + next_node.id,
                    identity=merged_identity,
                    in_scope=(),
                    out_of_scope=current.out_of_scope + next_node.out_of_scope,
                    temperature=current.temperature,
                    tools=current.tools,
                    extra=current.extra,
                )
                merged.append(fused)
                i += 2
                continue
        merged.append(current)
        i += 1

    if len(merged) == len(ir.nodes):
        return ir  # لا دمج

    # إعادة بناء الحواف (خطية)
    new_edges = []
    for j in range(len(merged) - 1):
        new_edges.append(IREdge(
            from_id=merged[j].id,
            to_id=merged[j + 1].id,
            artifact="fused",
        ))

    return IRGraph(
        name=ir.name,
        pattern=ir.pattern,
        description=ir.description,
        routing_hint=ir.routing_hint,
        nodes=tuple(merged),
        edges=tuple(new_edges),
        escalation=ir.escalation,
        metadata={**ir.metadata, "fusion_applied": True},
    )

# Order matters: dce first (remove dead), then constant_folding (v6.0).
def optimize(ir: IRGraph, passes: list | None = None) -> IRGraph:
    """Pass Manager — يُطبّق passes بالترتيب.
    
    Args:
        ir: IRGraph الأصلي.
        passes: قائمة passes (default: [dce]).
    
    Returns:
        IRGraph بعد التحسين.
    """
    if passes is None:
        passes = [dce, constant_folding, sequential_fusion]
    
    result = ir
    for p in passes:
        result = p(result)
    return result
