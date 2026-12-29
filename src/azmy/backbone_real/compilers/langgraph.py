from .base import CompilerPlugin
# -*- coding: utf-8 -*-
# backbone-workspace/exp2-library-expansion/export_langgraph.py
# المولّد v4.0b2 — يدعم Router + Sequential + Debate (LLM-powered)

import json
import os
import sys

# v4.0: linter is now a sibling module in the package
from ..linter import lint_project, print_report

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = CURRENT_DIR

# --- إعدادات المشروع ---

from .base import DEFAULT_DEBATE_MAX_ROUNDS, DEFAULT_LLM_MODEL
DEFAULT_MODEL = os.getenv("BACKBONE_LLM_MODEL", DEFAULT_LLM_MODEL)


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


from .base import escape_py_string


# =====================================================================
# Header: يطبع imports + get_llm + extract_text + filter_messages (router)
#         + filter_messages_debate (debate mode)
# =====================================================================
def emit_header(code):
    code.append("# -*- coding: utf-8 -*-\n")
    code.append("# كود مولّد تلقائياً بواسطة Backbone System - v4.0b2\n")
    code.append("import os\n")
    code.append("import json\n")
    code.append("import re\n")
    code.append("from typing import TypedDict, Annotated, Literal\n")
    code.append("import operator\n")
    code.append("from langgraph.graph import StateGraph, END\n")
    code.append("from langchain_google_genai import ChatGoogleGenerativeAI\n")
    code.append("from langchain_core.messages import HumanMessage, AIMessage, SystemMessage\n\n")
    code.append("MODEL_NAME = os.getenv('BACKBONE_LLM_MODEL', '" + DEFAULT_MODEL + "')\n")
    code.append("MODEL_LIST = os.getenv('BACKBONE_LLM_MODELS', MODEL_NAME).split(',')\n")
    code.append("MODEL_LIST = [m.strip() for m in MODEL_LIST if m.strip()]\n")
    code.append("if MODEL_NAME not in MODEL_LIST:\n")
    code.append("    MODEL_LIST.insert(0, MODEL_NAME)\n")
    code.append("MAX_ROUNDS = int(os.getenv('BACKBONE_DEBATE_MAX_ROUNDS', '3'))\n")
    code.append("ENABLE_ESCALATION = os.getenv('BACKBONE_DEBATE_ESCALATE', '0') == '1'\n")
    code.append("_ACTIVE_MODEL = {'name': None}\n\n")

    # get_llm
    code.append("def get_llm(temperature: float = 0.7):\n")
    code.append("    api_key = os.getenv('GOOGLE_API_KEY')\n")
    code.append("    if not api_key:\n")
    code.append("        raise ValueError('GOOGLE_API_KEY غير معيّن')\n")
    code.append("    if _ACTIVE_MODEL['name']:\n")
    code.append("        return ChatGoogleGenerativeAI(\n")
    code.append("            model=_ACTIVE_MODEL['name'],\n")
    code.append("            google_api_key=api_key,\n")
    code.append("            temperature=temperature,\n")
    code.append("        )\n")
    code.append("    last_err = None\n")
    code.append("    for m in MODEL_LIST:\n")
    code.append("        try:\n")
    code.append("            llm = ChatGoogleGenerativeAI(\n")
    code.append("                model=m,\n")
    code.append("                google_api_key=api_key,\n")
    code.append("                temperature=temperature,\n")
    code.append("            )\n")
    code.append("            _ACTIVE_MODEL['name'] = m\n")
    code.append("            print(f'[Backbone] النموذج النشط: {m}')\n")
    code.append("            return llm\n")
    code.append("        except Exception as e:\n")
    code.append("            last_err = e\n")
    code.append("            print(f'[Backbone] تعذّر استخدام {m}: {type(e).__name__}')\n")
    code.append("    raise RuntimeError('لا يوجد نموذج صالح في BACKBONE_LLM_MODELS. آخر خطأ: ' + str(last_err))\n\n")

    # extract_text
    # invoke_with_fallback: يجرّب النماذج عند فشل invoke
    code.append("def invoke_with_fallback(messages, temperature: float = 0.7):\n")
    code.append("    last_err = None\n")
    code.append("    for m in MODEL_LIST:\n")
    code.append("        try:\n")
    code.append("            llm = ChatGoogleGenerativeAI(\n")
    code.append("                model=m,\n")
    code.append("                google_api_key=os.getenv('GOOGLE_API_KEY'),\n")
    code.append("                temperature=temperature,\n")
    code.append("            )\n")
    code.append("            result = llm.invoke(messages)\n")
    code.append("            _ACTIVE_MODEL['name'] = m\n")
    code.append("            return result\n")
    code.append("        except Exception as e:\n")
    code.append("            last_err = e\n")
    code.append("            print(f'[Backbone] فشل {m}: {type(e).__name__}')\n")
    code.append("            continue\n")
    code.append("    raise RuntimeError('كل النماذج فشلت. آخر خطأ: ' + str(last_err))\n\n")
    code.append("def extract_text(response):\n")
    code.append("    content = response.content\n")
    code.append("    if isinstance(content, str):\n")
    code.append("        return content\n")
    code.append("    if isinstance(content, list):\n")
    code.append("        parts = []\n")
    code.append("        for block in content:\n")
    code.append("            if isinstance(block, str):\n")
    code.append("                parts.append(block)\n")
    code.append("            elif isinstance(block, dict):\n")
    code.append("                parts.append(block.get('text', ''))\n")
    code.append("            else:\n")
    code.append("                parts.append(str(block))\n")
    code.append("        return ''.join(parts)\n")
    code.append("    return str(content)\n\n")

    # filter_messages (router)
    code.append("def filter_messages(messages):\n")
    code.append("    return [m for m in messages if isinstance(m, HumanMessage)]\n\n")

    # filter_messages_debate: يمرر كل السياق لكن ينتهي بـ HumanMessage
    code.append("def filter_messages_debate(messages):\n")
    code.append("    msgs = list(messages)\n")
    code.append("    if not msgs or isinstance(msgs[-1], HumanMessage):\n")
    code.append("        return msgs\n")
    code.append("    return msgs + [HumanMessage(content='تابع دورك الآن بناءً على السياق أعلاه.')]\n\n")

    # AgentState
    code.append("class AgentState(TypedDict):\n")
    code.append("    messages: Annotated[list, operator.add]\n")
    code.append("    current_agent: str\n")
    code.append("    next_step: str\n")
    code.append("    round_number: Annotated[int, lambda x, y: y]\n\n")


# =====================================================================
# Router node
# =====================================================================
def emit_router_node(code, agent, target_roles):
    role = agent["role_id"]
    code.append("def " + role + "_node(state: AgentState):\n")
    code.append("    allowed = " + repr(list(target_roles)) + "\n")
    code.append("    system = SystemMessage(content=('صنّف رسالة المستخدم. اختر واحداً من: ' + str(allowed) + '. أجب بالاسم فقط.'))\n")
    code.append("    response = invoke_with_fallback([system] + filter_messages(state['messages']), temperature=0.0)\n")
    code.append("    chosen = extract_text(response).strip()\n")
    code.append("    if chosen not in allowed:\n")
    code.append("        for opt in allowed:\n")
    code.append("            if opt in chosen:\n")
    code.append("                chosen = opt\n")
    code.append("                break\n")
    code.append("        else:\n")
    code.append("            chosen = allowed[0]\n")
    code.append("    return {'messages': [response], 'current_agent': '" + role + "', 'next_step': chosen}\n\n")


# =====================================================================
# عقدة وكيل عادية (router mode)
# =====================================================================
def emit_router_with_command(code, agent, target_roles):
    """Emit router node that returns Command(goto=..., update=...)."""
    role = agent["role_id"]
    code.append("from langgraph.types import Command\n\n")
    code.append("def " + role + "_node(state: AgentState) -> Command:\n")
    code.append("    system = SystemMessage(content=(\"" + escape_py_string(agent.get("identity", "")) + "\"))\n")
    code.append("    response = invoke_with_fallback([system] + filter_messages(state['messages']))\n")
    code.append("    text = extract_text(response).strip()\n")
    code.append("    target = None\n")
    code.append("    for t in " + repr(list(target_roles)) + ":\n")
    code.append("        if t in text.lower():\n")
    code.append("            target = t\n")
    code.append("            break\n")
    code.append("    if target is None:\n")
    code.append("        target = " + repr(target_roles[0] if target_roles else "END") + "\n")
    code.append("    return Command(goto=target, update={'current_agent': target, 'messages': [response]})\n\n")


def emit_agent_node(code, agent, temperature=0.7):
    role = agent["role_id"]
    identity = escape_py_string(agent["identity"])
    code.append("def " + role + "_node(state: AgentState):\n")
    code.append("    system = SystemMessage(content=('أنت وكيل ذكي. دورك: " + identity + ". اكتب بالعربية الفصحى.'))\n")
    code.append("    response = invoke_with_fallback([system] + filter_messages(state['messages']), temperature=" + str(temperature) + ")\n")
    code.append("    return {'messages': [response], 'current_agent': '" + role + "', 'next_step': 'END'}\n\n")


# =====================================================================
# Debate: بناء system prompt مفصّل من العقد
# =====================================================================
def build_debate_system_prompt(agent, extra=""):
    identity = agent["identity"]
    in_scope = "، ".join(agent.get("in_scope", []))
    out_scope = "، ".join(agent.get("out_of_scope", []))
    on_oos = agent.get("on_out_of_scope", "")
    parts = [
        "أنت " + identity + ".",
        "مهامك المسموحة: " + in_scope + ".",
        "ما هو خارج نطاقك: " + out_scope + ".",
        "إن طُلب منك شيء خارج نطاقك قل: " + on_oos,
    ]
    if extra:
        parts.append(extra)
    parts.append("اكتب بالعربية الفصحى وبإيجاز واضح (٣-٦ جمل).")
    return "\n".join(parts)


def emit_debate_judge_open(code, agent):
    role = agent["role_id"]
    system_txt = build_debate_system_prompt(
        agent,
        "أنت الآن تفتتح المناظرة. حدد موضوع المناظرة في جملة واحدة، ثم صُغ سؤالاً محورياً واضحاً للمتناظرين. لا تُصدر حكماً بعد."
    )
    code.append("def " + role + "_open_node(state: AgentState):\n")
    code.append("    system = SystemMessage(content=(\"" + escape_py_string(system_txt) + "\"))\n")
    code.append("    response = invoke_with_fallback([system] + filter_messages_debate(state['messages']), temperature=0.0)\n")
    code.append("    return {'messages': [response], 'current_agent': '" + role + "_open', 'next_step': 'risk_debater', 'round_number': 0}\n\n")


def emit_debate_debater_node(code, agent, side, temperature=0.7):
    """side: 'risk' أو 'opportunity' لتخصيص التعليمات."""
    role = agent["role_id"]
    if side == "risk":
        extra = "قدّم حجج المخاطر بشكل نقاط مرقمة. اقرأ حجج الفرص السابقة وردّ عليها بإيجاز قبل أن تضيف مخاطر جديدة."
    else:
        extra = "قدّم حجج الفرص بشكل نقاط مرقمة. اقرأ حجج المخاطر السابقة وردّ عليها بإيجاز قبل أن تضيف فرصاً جديدة."
    system_txt = build_debate_system_prompt(agent, extra)
    code.append("def " + role + "_node(state: AgentState):\n")
    code.append("    system = SystemMessage(content=(\"" + escape_py_string(system_txt) + "\"))\n")
    code.append("    response = invoke_with_fallback([system] + filter_messages_debate(state['messages']), temperature=" + str(temperature) + ")\n")
    if side == "risk":
        # نزيد round_number فقط في risk_debater (أول عقدة في الجولة)
        code.append("    new_round = int(state.get('round_number', 0)) + 1\n")
        code.append("    return {'messages': [response], 'current_agent': '" + role + "', 'next_step': 'opportunity_debater', 'round_number': new_round}\n\n")
    else:
        code.append("    return {'messages': [response], 'current_agent': '" + role + "', 'next_step': 'should_continue', 'round_number': int(state.get('round_number', 1))}\n\n")


def emit_debate_should_continue(code):
    code.append("def should_continue(state: AgentState):\n")
    code.append("    r = int(state.get('round_number', 1))\n")
    code.append("    if r >= MAX_ROUNDS:\n")
    code.append("        return 'judge_final'\n")
    code.append("    return 'risk_debater'\n\n")


def emit_debate_judge_final(code, agent):
    role = agent["role_id"]
    system_txt = build_debate_system_prompt(
        agent,
        "بناءً على المناظرة أعلاه، أصدر حكماً نهائياً. صيغة الرد يجب أن تكون JSON فقط بالشكل: "
        '{"verdict": "approve|reject|tie", "rationale": "..."}'
        " . إن كان الموضوع متعادلاً اكتب verdict=tie."
    )
    code.append("def " + role + "_final_node(state: AgentState):\n")
    code.append("    system = SystemMessage(content=(\"" + escape_py_string(system_txt) + "\"))\n")
    code.append("    response = invoke_with_fallback([system] + filter_messages_debate(state['messages']), temperature=0.2)\n")
    code.append("    raw = extract_text(response)\n")
    code.append("    verdict = 'tie'\n")
    code.append("    try:\n")
    code.append("        m = re.search(r'\\{.*\\}', raw, re.DOTALL)\n")
    code.append("        if m:\n")
    code.append("            parsed = json.loads(m.group(0))\n")
    code.append("            verdict = parsed.get('verdict', 'tie')\n")
    code.append("    except Exception:\n")
    code.append("        pass\n")
    code.append("    nxt = 'human_escalator' if (verdict == 'tie' and ENABLE_ESCALATION) else 'END'\n")
    code.append("    return {'messages': [response], 'current_agent': '" + role + "_final', 'next_step': nxt, 'round_number': int(state.get('round_number', MAX_ROUNDS))}\n\n")


def emit_debate_judge_final_router(code, agents):
    """conditional edge من judge_final إلى human_escalator أو END."""
    code.append("def judge_final_router(state: AgentState):\n")
    code.append("    return state.get('next_step', 'END')\n\n")


def emit_human_escalator(code, agent):
    role = agent["role_id"]
    system_txt = build_debate_system_prompt(
        agent,
        "أنشئ تذكرة تصعيد بصيغة JSON فقط: "
        '{"escalation_ticket": "...", "assigned_to": "...", "reason": "..."}'
    )
    code.append("def " + role + "_node(state: AgentState):\n")
    # Optional interrupt path (BACKBONE_INTERRUPT=1)
    code.append("    if os.getenv('BACKBONE_INTERRUPT', '0') == '1':\n")
    code.append("        from langgraph.types import interrupt\n")
    code.append("        human_input = interrupt({\n")
    code.append("            'question': 'الحالة تحتاج تدخل بشري',\n")
    code.append("            'current_agent': '" + role + "',\n")
    code.append("            'last_messages': [m.content for m in state['messages'][-3:]],\n")
    code.append("        })\n")
    code.append("        return {'messages': [AIMessage(content=str(human_input))], 'current_agent': '" + role + "', 'next_step': 'END', 'round_number': int(state.get('round_number', 0))}\n")
    # Default path (no interrupt)
    code.append("    system = SystemMessage(content=(\"" + escape_py_string(system_txt) + "\"))\n")
    code.append("    response = invoke_with_fallback([system] + filter_messages_debate(state['messages']), temperature=0.1)\n")
    code.append("    return {'messages': [response], 'current_agent': '" + role + "', 'next_step': 'END', 'round_number': int(state.get('round_number', 0))}\n\n")


# =====================================================================
# المُنسّق الرئيسي
# =====================================================================


# ═══════════════════════════════════════════════════════════════════════
# v4.0 Wrapper — CompilerPlugin interface
# ═══════════════════════════════════════════════════════════════════════
from .base import write_generated as _write_generated


def emit_debate_subgraph(code, agents):
    """Emit debate using a subgraph for the round (BACKBONE_LG_SUBGRAPH=1)."""
    judge = next((a for a in agents if a["role_id"] == "judge"), None)
    risk = next((a for a in agents if a["role_id"] == "risk_debater"), None)
    opp = next((a for a in agents if a["role_id"] == "opportunity_debater"), None)
    esc = next((a for a in agents if a["role_id"] == "human_escalator"), None)
    if not (judge and risk and opp):
        raise ValueError("debate requires judge + risk_debater + opportunity_debater")

    emit_debate_judge_open(code, judge)
    emit_debate_debater_node(code, risk, "risk")
    emit_debate_debater_node(code, opp, "opportunity")
    emit_debate_judge_final(code, judge)
    if esc:
        emit_human_escalator(code, esc)

    # Subgraph: risk + opp (one round)
    code.append("def build_debate_round_subgraph():\n")
    code.append("    sub = StateGraph(AgentState)\n")
    code.append("    sub.add_node('risk_debater', risk_debater_node)\n")
    code.append("    sub.add_node('opportunity_debater', opportunity_debater_node)\n")
    code.append("    sub.set_entry_point('risk_debater')\n")
    code.append("    sub.add_edge('risk_debater', 'opportunity_debater')\n")
    code.append("    sub.add_edge('opportunity_debater', END)\n")
    code.append("    return sub.compile()\n\n")

    # Router for subgraph loop
    code.append("def debate_round_router(state: AgentState):\n")
    code.append("    r = int(state.get('round_number', 1))\n")
    code.append("    if r >= MAX_ROUNDS:\n")
    code.append("        return 'judge_final'\n")
    code.append("    return 'debate_round'\n\n")

    # Main workflow
    code.append("workflow = StateGraph(AgentState)\n")
    code.append("workflow.add_node('judge_open', judge_open_node)\n")
    code.append("workflow.add_node('debate_round', build_debate_round_subgraph())\n")
    code.append("workflow.add_node('judge_final', judge_final_node)\n")
    if esc:
        code.append("workflow.add_node('human_escalator', human_escalator_node)\n")
    code.append("workflow.set_entry_point('judge_open')\n")
    code.append("workflow.add_edge('judge_open', 'debate_round')\n")
    code.append("workflow.add_conditional_edges('debate_round', debate_round_router, {\n")
    code.append("    'debate_round': 'debate_round',\n")
    code.append("    'judge_final': 'judge_final',\n")
    code.append("})\n")
    code.append("workflow.add_conditional_edges('judge_final', judge_final_router, {\n")
    if esc:
        code.append("    'human_escalator': 'human_escalator',\n")
    code.append("    'END': END,\n")
    code.append("})\n")
    if esc:
        code.append("workflow.add_edge('human_escalator', END)\n")

    emit_compile_with_checkpoint(code)


def emit_compile_with_checkpoint(code):
    """Emit app = workflow.compile() with optional MemorySaver checkpointer."""
    code.append("\nif os.getenv('BACKBONE_CHECKPOINT', '0') == '1':\n")
    code.append("    from langgraph.checkpoint.memory import MemorySaver\n")
    code.append("    app = workflow.compile(checkpointer=MemorySaver())\n")
    code.append("else:\n")
    code.append("    app = workflow.compile()\n")


class LangGraphCompiler(CompilerPlugin):
    """Compile a contract to LangGraph code (v4.0 plugin API)."""

    name = "langgraph"
    supported_patterns = ("router", "debate", "sequential")

    def compile(self, contract: dict, output_dir):
        """Compile contract → output_dir/generated_graph.py. Returns [path]."""
        from pathlib import Path as _Path
        from .base import to_ir, ir_to_legacy_agents

        output_dir = _Path(output_dir)
        ir = to_ir(contract)
        pattern = ir.pattern
        if pattern not in self.supported_patterns:
            raise ValueError(
                f"LangGraphCompiler does not support pattern '{pattern}'. "
                f"Supported: {self.supported_patterns}"
            )

        agents = ir_to_legacy_agents(ir)
        code: list[str] = []
        emit_header(code)

        if pattern == "router":
            # ديناميكي: أول وكيل = الموجّه
            router_name = agents[0]["role_id"]
            target_roles = [
                a["role_id"] for a in agents if a["role_id"] != router_name
            ]
            use_command = os.getenv("BACKBONE_LG_COMMAND", "0") == "1"
            for agent in agents:
                if agent["role_id"] == router_name:
                    if use_command:
                        emit_router_with_command(code, agent, target_roles)
                    else:
                        emit_router_node(code, agent, target_roles)
                else:
                    emit_agent_node(code, agent)
            code.append("workflow = StateGraph(AgentState)\n\n")
            for agent in agents:
                code.append(
                    "workflow.add_node('" + agent["role_id"] + "', "
                    + agent["role_id"] + "_node)\n"
                )
            code.append("\nworkflow.set_entry_point('" + router_name + "')\n\n")
            code.append("def route_logic(state: AgentState):\n")
            code.append("    return state['next_step']\n\n")
            code.append(
                "workflow.add_conditional_edges('" + router_name + "', "
                "route_logic, {\n"
            )
            for r in target_roles:
                code.append("    '" + r + "': '" + r + "',\n")
            code.append("    'END': END,\n")
            code.append("})\n\n")
            for agent in agents:
                if agent["role_id"] != router_name:
                    code.append(
                        "workflow.add_edge('" + agent["role_id"]
                        + "', END)\n"
                    )
            emit_compile_with_checkpoint(code)
            code.append("print('تم تجميع الرسم البياني بنجاح!')\n")

        elif pattern == "debate" and os.getenv("BACKBONE_LG_SUBGRAPH", "0") == "1":
            emit_debate_subgraph(code, agents)
        elif pattern == "debate":
            judge_open_agent = None
            risk_agent = None
            opp_agent = None
            escalator_agent = None
            for a in agents:
                rid = a["role_id"]
                if rid == "judge":
                    judge_open_agent = a
                elif rid == "risk_debater":
                    risk_agent = a
                elif rid == "opportunity_debater":
                    opp_agent = a
                elif rid == "human_escalator":
                    escalator_agent = a

            if judge_open_agent:
                emit_debate_judge_open(code, judge_open_agent)
            if risk_agent:
                emit_debate_debater_node(code, risk_agent, "risk")
            if opp_agent:
                emit_debate_debater_node(code, opp_agent, "opportunity")
            if judge_open_agent:
                emit_debate_judge_final(code, judge_open_agent)
            if escalator_agent:
                emit_human_escalator(code, escalator_agent)

            code.append("\nworkflow = StateGraph(DebateState)\n\n")
            code.append(
                "workflow.add_node('judge_open', judge_open_node)\n"
            )
            code.append(
                "workflow.add_node('risk_debater', risk_debater_node)\n"
            )
            code.append(
                "workflow.add_node('opportunity_debater', "
                "opportunity_debater_node)\n"
            )
            code.append(
                "workflow.add_node('judge_final', judge_final_node)\n"
            )
            code.append(
                "workflow.set_entry_point('judge_open')\n\n"
            )
            code.append(
                "workflow.add_edge('judge_open', 'risk_debater')\n"
            )
            code.append(
                "workflow.add_edge('risk_debater', 'opportunity_debater')\n"
            )
            code.append(
                "workflow.add_conditional_edges("
                "'opportunity_debater', should_continue, "
                "{'risk_debater': 'risk_debater', 'judge_final': 'judge_final'})\n"
            )
            code.append(
                "workflow.add_edge('judge_final', END)\n"
            )
            emit_compile_with_checkpoint(code)
            code.append("print('تم تجميع المناظرة بنجاح!')\n")

        elif pattern == "sequential":
            # Sequential LangGraph — minimal linear flow
            for agent in agents:
                emit_agent_node(code, agent)
            code.append("\nworkflow = StateGraph(AgentState)\n\n")
            for agent in agents:
                code.append(
                    "workflow.add_node('" + agent["role_id"] + "', "
                    + agent["role_id"] + "_node)\n"
                )
            if agents:
                code.append(
                    "workflow.set_entry_point('"
                    + agents[0]["role_id"] + "')\n\n"
                )
                for i in range(len(agents) - 1):
                    code.append(
                        "workflow.add_edge('" + agents[i]["role_id"]
                        + "', '" + agents[i + 1]["role_id"] + "')\n"
                    )
                code.append(
                    "workflow.add_edge('" + agents[-1]["role_id"]
                    + "', END)\n"
                )
            emit_compile_with_checkpoint(code)
            code.append("print('تم تجميع التدفق الخطي بنجاح!')\n")

        return [_write_generated(output_dir, "generated_graph.py", code)]
