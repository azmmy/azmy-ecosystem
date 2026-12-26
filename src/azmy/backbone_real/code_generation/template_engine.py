"""
Template Engine - محرك القوالب
محرك قوالب بسيط (Jinja-like) لتوليد نصوص وكود من قوالب.
Zero external dependencies. Uses only built-in 're' and 'string'.
"""
import re
from typing import Dict, Any, Optional


class TemplateEngine:
    """محرك قوالب بسيط يدعم استبدال المتغيرات والحلقات البسيطة"""

    def __init__(self):
        self._templates: Dict[str, str] = {}

    def register_template(self, name: str, template: str) -> None:
        """تسجيل قالب جديد"""
        self._templates[name] = template

    def render(self, template_name: str, context: Dict[str, Any]) -> str:
        """تصيير قالب مع سياق محدد"""
        if template_name not in self._templates:
            raise ValueError(f"Template '{template_name}' not found")

        template = self._templates[template_name]
        return self._render_string(template, context)

    def render_string(self, template_string: str, context: Dict[str, Any]) -> str:
        """تصيير نص قالب مباشر"""
        return self._render_string(template_string, context)

    def _render_string(self, template: str, context: Dict[str, Any]) -> str:
        """المنطق الداخلي للتصيير"""
        # معالجة الحلقات البسيطة: {% for item in items %} ... {% endfor %}
        template = self._process_loops(template, context)

        # معالجة الشروط البسيطة: {% if condition %} ... {% endif %}
        template = self._process_conditionals(template, context)

        # استبدال المتغيرات: {{ variable }}
        template = self._replace_variables(template, context)

        return template

    def _replace_variables(self, template: str, context: Dict[str, Any]) -> str:
        """استبدال المتغيرات {{ var }}"""
        def replacer(match):
            var_path = match.group(1).strip()
            value = self._get_nested_value(context, var_path)
            return str(value) if value is not None else ""

        return re.sub(r"\{\{\s*([^}]+)\s*\}\}", replacer, template)

    def _get_nested_value(self, context: Dict[str, Any], path: str) -> Any:
        """الحصول على قيمة متغير متداخل (مثل: user.name)"""
        parts = path.split(".")
        value = context
        for part in parts:
            if isinstance(value, dict) and part in value:
                value = value[part]
            else:
                return None
        return value

    def _process_loops(self, template: str, context: Dict[str, Any]) -> str:
        """معالجة الحلقات {% for item in items %} ... {% endfor %}"""
        loop_pattern = re.compile(
            r"\{%\s*for\s+(\w+)\s+in\s+(\w+)\s*%\}(.*?)\{%\s*endfor\s*%\}",
            re.DOTALL
        )

        def loop_replacer(match):
            item_var = match.group(1)
            list_var = match.group(2)
            loop_body = match.group(3)

            items = context.get(list_var, [])
            if not isinstance(items, list):
                return ""

            result = []
            for item in items:
                loop_context = {**context, item_var: item}
                rendered = self._render_string(loop_body, loop_context)
                result.append(rendered)

            return "".join(result)

        return loop_pattern.sub(loop_replacer, template)

    def _process_conditionals(self, template: str, context: Dict[str, Any]) -> str:
        """معالجة الشروط {% if condition %} ... {% endif %}"""
        if_pattern = re.compile(
            r"\{%\s*if\s+(\w+)\s*%\}(.*?)\{%\s*endif\s*%\}",
            re.DOTALL
        )

        def if_replacer(match):
            condition_var = match.group(1)
            if_body = match.group(2)

            condition_value = context.get(condition_var, False)
            if condition_value:
                return self._render_string(if_body, context)
            return ""

        return if_pattern.sub(if_replacer, template)

    def list_templates(self) -> list:
        """قائمة بأسماء القوالب المسجلة"""
        return list(self._templates.keys())
