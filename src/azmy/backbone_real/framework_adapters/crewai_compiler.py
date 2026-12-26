"""
CrewAI Compiler - محول CrewAI
يحول مواصفات الوكلاء إلى أكواد Python متوافقة مع هيكلية CrewAI (Agent & Task).
Zero external dependencies.
"""
import textwrap
from typing import Dict, Any

class CrewAICompiler:
    def generate_agent_code(self, name: str, role: str, goal: str, backstory: str, tools: list) -> str:
        """توليد كود وكيل CrewAI"""
        tools_str = ", ".join([f"get_{t.lower().replace(' ', '_')}_tool()" for t in tools]) if tools else "[]"
        
        return textwrap.dedent(f'''
        from crewai import Agent

        {name.lower()}_agent = Agent(
            role="{role}",
            goal="{goal}",
            backstory="{backstory}",
            tools={tools_str},
            allow_delegation=False,
            verbose=True
        )
        ''').strip()

    def generate_task_code(self, name: str, description: str, expected_output: str, agent_name: str) -> str:
        """توليد كود مهمة CrewAI"""
        return textwrap.dedent(f'''
        from crewai import Task

        {name.lower()}_task = Task(
            description="{description}",
            expected_output="{expected_output}",
            agent={agent_name.lower()}_agent
        )
        ''').strip()
