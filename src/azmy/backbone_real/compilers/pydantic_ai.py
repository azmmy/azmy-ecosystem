from .base import CompilerPlugin
# -*- coding: utf-8 -*-
# export_pydantic_ai.py — v3.1c: يدعم sequential + router + debate
import os
import sys


from .base import DEFAULT_LLM_MODEL
DEFAULT_MODEL = os.getenv("BACKBONE_LLM_MODEL", DEFAULT_LLM_MODEL)


from .base import escape_py_string

def emit_header(code):
    code.append("# -*- coding: utf-8 -*-\n")
    code.append("# مولّد Pydantic AI - v3.1c\n")
    code.append("import os\n")
    code.append("import asyncio\n")
    code.append("from pydantic_ai import Agent\n\n")
    code.append("MODEL = os.getenv('BACKBONE_LLM_MODEL', '" + DEFAULT_MODEL + "')\n")
    code.append("PYDANTIC_MODEL = 'google:' + MODEL\n")
    code.append("MAX_ROUNDS = int(os.getenv('BACKBONE_DEBATE_MAX_ROUNDS', '3'))\n\n")


def emit_tool_wrappers(code, agents):
    """Emit wrapper functions for every tool mentioned in any agent's contract."""
    all_tools = set()
    for agent in agents:
        for tool in (agent.get("tools") or []):
            all_tools.add(tool)
    if not all_tools:
        return False
    code.append("from pydantic_ai import RunContext\n\n")
    for tool in sorted(all_tools):
        code.append("def " + tool + "_tool(ctx: RunContext, query: str = '') -> str:\n")
        code.append("    return f'[mock_tool:" + tool + "] {query}'\n\n")
    return True


def emit_deps_class(code, dependencies):
    """Emit a @dataclass Deps with fields from contract['dependencies']."""
    if not dependencies:
        return False
    code.append("from dataclasses import dataclass\n\n")
    code.append("@dataclass\nclass Deps:\n")
    for dep in dependencies:
        if isinstance(dep, str):
            code.append("    " + dep + ": str = ''\n")
        elif isinstance(dep, dict):
            name = dep.get("name", "field")
            typ = dep.get("type", "str")
            default = dep.get("default", "''" if typ == "str" else "0")
            code.append("    " + name + ": " + typ + " = " + str(default) + "\n")
    code.append("\n")
    return True


def emit_agent(code, role, sp, tools=None, output_type=None, deps_type=None, retries=None):
    """Emit Agent(...) with optional tools, output_type, deps_type, retries."""
    parts = ["PYDANTIC_MODEL"]
    if output_type:
        parts.append("output_type=" + output_type)
    if tools:
        parts.append("tools=[" + ", ".join(t + "_tool" for t in tools) + "]")
    if deps_type:
        parts.append("deps_type=" + deps_type)
    if retries:
        parts.append("retries=" + str(retries))
    parts.append('system_prompt=("' + escape_py_string(sp) + '")')
    code.append(role + " = Agent(" + ", ".join(parts) + ")\n\n")


def emit_sequential(code, agents):
    emit_tool_wrappers(code, agents)
    for agent in agents:
        role = agent["role_id"]
        identity = escape_py_string(agent["identity"])
        in_scope = "، ".join(agent.get("in_scope", []))
        out_scope = "، ".join(agent.get("out_of_scope", []))
        sp = (
            "أنت " + identity + ". مهامك: " + in_scope
            + ". خارج نطاقك: " + out_scope + ". اكتب بالعربية الفصحى (٣-٦ جمل)."
        )
        tools = agent.get("tools") or []
        emit_agent(code, role, sp, tools=tools)

    code.append("async def run_pipeline(topic: str) -> dict:\n")
    code.append("    results = {}\n")
    code.append("    current_input = topic\n")
    for i, agent in enumerate(agents):
        role = agent["role_id"]
        code.append("    print(f'--> تشغيل: " + role + "')\n")
        code.append("    r_" + str(i) + " = await " + role + ".run(current_input)\n")
        code.append("    results['" + role + "'] = r_" + str(i) + ".output\n")
        code.append("    current_input = r_" + str(i) + ".output\n")
    code.append("    return results\n\n")


def emit_router(code, agents):
    emit_tool_wrappers(code, agents)
    router_agent = agents[0]
    others = agents[1:]
    targets = [a["role_id"] for a in others]

    # T1: تعريف RouterOutput (Literal) للتوجيه المُقيَّد بالنوع
    literal_targets = "Literal[" + ", ".join(repr(t) for t in targets) + "]"
    code.append("from typing import Literal\n")
    code.append("from pydantic import BaseModel\n\n")
    code.append("class RouterOutput(BaseModel):\n")
    code.append("    chosen_agent: " + literal_targets + "\n\n")

    for agent in agents:
        role = agent["role_id"]
        if role == router_agent["role_id"]:
            sp = "صنّف رسالة المستخدم. اختر واحداً من: " + ", ".join(targets) + "."
            emit_agent(code, role, sp, output_type="RouterOutput")
        else:
            identity = escape_py_string(agent["identity"])
            in_scope = "، ".join(agent.get("in_scope", []))
            sp = "أنت " + identity + ". مهامك: " + in_scope + ". اكتب بالعربية الفصحى."
            tools = agent.get("tools") or []
            emit_agent(code, role, sp, tools=tools)

    code.append("async def run_router(user_msg: str) -> dict:\n")
    code.append("    results = {}\n")
    code.append("    print('--> تشغيل router')\n")
    code.append("    r_router = await " + router_agent["role_id"] + ".run(user_msg)\n")
    code.append("    chosen = r_router.output.chosen_agent\n")  # T1: type-safe Literal
    code.append("    results['router_decision'] = chosen\n")
    code.append("    targets = " + repr(targets) + "\n")
    code.append("    results['chosen_agent'] = chosen\n")
    code.append("    print(f'--> الوكيل المختار: {chosen}')\n")
    code.append("    agents_map = {\n")
    for a in others:
        code.append("        '" + a["role_id"] + "': " + a["role_id"] + ",\n")
    code.append("    }\n")
    code.append("    r_agent = await agents_map[chosen].run(user_msg)\n")
    code.append("    results['agent_response'] = r_agent.output\n")
    code.append("    return results\n\n")


def emit_debate(code, agents):
    emit_tool_wrappers(code, agents)
    emit_deps_class(code, _CURRENT_DEPS)
    _dt = "Deps" if _CURRENT_DEPS else None
    _rt = int(os.getenv("BACKBONE_RETRIES", "0"))
    _retries = _rt if _rt > 0 else None
    # نبحث عن الوكلاء المطلوبين
    judge = None
    risk = None
    opp = None
    escalator = None
    for a in agents:
        if a["role_id"] == "judge":
            judge = a
        elif a["role_id"] == "risk_debater":
            risk = a
        elif a["role_id"] == "opportunity_debater":
            opp = a
        elif a["role_id"] == "human_escalator":
            escalator = a

    if not (judge and risk and opp):
        print("❌ Debate يحتاج: judge + risk_debater + opportunity_debater")
        sys.exit(2)

    # judge_open
    jid = judge["identity"]
    sp_open = "أنت " + jid + ". افتتح المناظرة: حدد الموضوع في جملة، ثم اطرح سؤالاً محورياً. لا تُصدر حكماً."
    emit_agent(code, "judge_open", sp_open, deps_type=_dt, retries=_retries)

    # risk
    rid = risk["identity"]
    sp_risk = "أنت " + rid + ". قدّم حجج المخاطر مرقّمة. اقرأ حجج الفرص السابقة وردّ عليها."
    emit_agent(code, "risk_debater", sp_risk, tools=risk.get("tools") or [], deps_type=_dt, retries=_retries)

    # opp
    oid = opp["identity"]
    sp_opp = "أنت " + oid + ". قدّم حجج الفرص مرقّمة. اقرأ حجج المخاطر السابقة وردّ عليها."
    emit_agent(code, "opportunity_debater", sp_opp, tools=opp.get("tools") or [], deps_type=_dt, retries=_retries)

    # judge_final
    sp_final = (
        "أنت " + jid + ". بناءً على المناظرة، أصدر حكماً نهائياً بصيغة JSON: "
        '{"verdict": "approve|reject|tie", "rationale": "..."}'
    )
    # Optional structured output for judge_final
    if os.getenv("BACKBONE_STRUCTURED", "0") == "1":
        code.append("from pydantic import BaseModel\n\n")
        code.append("class DebateOutput(BaseModel):\n")
        code.append("    verdict: str\n")
        code.append("    rationale: str\n\n")
        emit_agent(code, "judge_final", sp_final, deps_type=_dt, output_type="DebateOutput", retries=_retries)
    else:
        emit_agent(code, "judge_final", sp_final, deps_type=_dt, retries=_retries)

    # escalator (اختياري)
    if escalator:
        eid = escalator["identity"]
        sp_esc = "أنت " + eid + ". أنشئ تذكرة تصعيد بصيغة JSON."
        emit_agent(code, "human_escalator", sp_esc, tools=escalator.get("tools") or [], deps_type=_dt, retries=_retries)

    # دالة التشغيل
    code.append("async def run_debate(topic: str) -> dict:\n")
    code.append("    results = {}\n")
    code.append("    print('--> judge_open')\n")
    code.append("    r_open = await judge_open.run(topic)\n")
    code.append("    transcript = 'الموضوع: ' + r_open.output + '\\n\\n'\n")
    code.append("    results['opening'] = r_open.output\n")
    code.append("    for rnd in range(1, MAX_ROUNDS + 1):\n")
    code.append("        print(f'--> الجولة {rnd}: risk_debater')\n")
    code.append("        r_r = await risk_debater.run(transcript)\n")
    code.append("        transcript += f'\\n[مخاطر جولة {rnd}]:\\n{r_r.output}\\n'\n")
    code.append("        results[f'risk_round_{rnd}'] = r_r.output\n")
    code.append("        print(f'--> الجولة {rnd}: opportunity_debater')\n")
    code.append("        r_o = await opportunity_debater.run(transcript)\n")
    code.append("        transcript += f'\\n[فرص جولة {rnd}]:\\n{r_o.output}\\n'\n")
    code.append("        results[f'opp_round_{rnd}'] = r_o.output\n")
    code.append("    print('--> judge_final')\n")
    code.append("    r_final = await judge_final.run(transcript)\n")
    code.append("    results['verdict'] = r_final.output\n")
    if escalator:
        code.append("    import json as _json\n")
        code.append("    try:\n")
        code.append("        verdict_data = _json.loads(r_final.output)\n")
        code.append("        if verdict_data.get('verdict') == 'tie':\n")
        code.append("            print('--> human_escalator')\n")
        code.append("            r_esc = await human_escalator.run(transcript + '\\n\\nالحكم: ' + r_final.output)\n")
        code.append("            results['escalation'] = r_esc.output\n")
        code.append("    except Exception:\n")
        code.append("        pass\n")
    code.append("    return results\n\n")


def emit_main(code, pattern):
    code.append("if __name__ == '__main__':\n")
    code.append("    import sys\n")
    code.append("    user_input = sys.argv[1] if len(sys.argv) > 1 else 'اختبر النظام.'\n")
    fn = {"sequential": "run_pipeline", "router": "run_router", "debate": "run_debate"}[pattern]
    code.append("    results = asyncio.run(" + fn + "(user_input))\n")
    code.append("    print('=' * 60)\n")
    code.append("    for k, v in results.items():\n")
    code.append("        print(f'\\n[{k}]')\n")
    code.append("        print(v)\n")


# ═══════════════════════════════════════════════════════════════════════
# v4.0 Wrapper — CompilerPlugin interface
# ═══════════════════════════════════════════════════════════════════════
from .base import write_generated as _write_generated


class PydanticAICompiler(CompilerPlugin):
    """Compile a contract to Pydantic AI code (v4.0 plugin API)."""

    name = "pydantic_ai"
    supported_patterns = ("router", "debate", "sequential")

    def compile(self, contract: dict, output_dir):
        """Compile contract → output_dir/generated_pydantic_ai.py."""
        from pathlib import Path as _Path
        from .base import to_ir, ir_to_legacy_agents

        output_dir = _Path(output_dir)
        ir = to_ir(contract)
        pattern = ir.pattern
        if pattern not in self.supported_patterns:
            raise ValueError(
                f"PydanticAICompiler does not support pattern '{pattern}'. "
                f"Supported: {self.supported_patterns}"
            )

        agents = ir_to_legacy_agents(ir)
        global _CURRENT_DEPS
        _CURRENT_DEPS = list(contract.get("dependencies") or [])
        code: list[str] = []
        emit_header(code)

        if pattern == "sequential":
            emit_sequential(code, agents)
        elif pattern == "router":
            emit_router(code, agents)
        elif pattern == "debate":
            emit_debate(code, agents)

        emit_main(code, pattern)
        return [_write_generated(
            output_dir, "generated_pydantic_ai.py", code
        )]
