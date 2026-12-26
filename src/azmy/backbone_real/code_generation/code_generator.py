"""
Code Generator - مولد الشيفرة الذاتية
يولد كود Python من مواصفات نصية باستخدام محرك القوالب.
Zero external dependencies. Uses built-in 'ast' and 'textwrap'.
"""
import ast
import textwrap
from typing import Dict, Any, Optional
from .template_engine import TemplateEngine


class CodeGenerator:
    """مولد شيفرة Python من مواصفات عالية المستوى"""

    def __init__(self):
        self._template_engine = TemplateEngine()
        self._register_default_templates()

    def _register_default_templates(self) -> None:
        """تسجيل القوالب الافتراضية"""
        # قالب دالة بسيطة
        self._template_engine.register_template(
            "function",
            textwrap.dedent("""
            def {{ function_name }}({{ parameters }}):
                \"\"\"{{ docstring }}\"\"\"
                {{ body }}
            """).strip()
        )

        # قالب فئة بسيطة
        self._template_engine.register_template(
            "class",
            textwrap.dedent("""
            class {{ class_name }}:
                \"\"\"{{ docstring }}\"\"\"
                
                def __init__(self{{ init_params }}):
                    {{ init_body }}
                
                {{ methods }}
            """).strip()
        )

        # قالب استيراد
        self._template_engine.register_template(
            "import",
            "import {{ module_name }}"
        )

    def generate_function(
        self,
        function_name: str,
        parameters: str = "",
        docstring: str = "",
        body: str = "pass"
    ) -> str:
        """توليد دالة Python"""
        context = {
            "function_name": function_name,
            "parameters": parameters,
            "docstring": docstring,
            "body": body
        }
        return self._template_engine.render("function", context)

    def generate_class(
        self,
        class_name: str,
        docstring: str = "",
        init_params: str = "",
        init_body: str = "pass",
        methods: str = ""
    ) -> str:
        """توليد فئة Python"""
        context = {
            "class_name": class_name,
            "docstring": docstring,
            "init_params": init_params,
            "init_body": init_body,
            "methods": methods
        }
        return self._template_engine.render("class", context)

    def generate_import(self, module_name: str) -> str:
        """توليد_statement استيراد"""
        context = {"module_name": module_name}
        return self._template_engine.render("import", context)

    def generate_from_spec(self, spec: Dict[str, Any]) -> str:
        """توليد كود من مواصفة كاملة"""
        code_parts = []

        # توليد الاستيرادات
        for imp in spec.get("imports", []):
            code_parts.append(self.generate_import(imp))

        # توليد الفئات
        for cls in spec.get("classes", []):
            code_parts.append(self.generate_class(
                class_name=cls["name"],
                docstring=cls.get("docstring", ""),
                init_params=cls.get("init_params", ""),
                init_body=cls.get("init_body", "pass"),
                methods=cls.get("methods", "")
            ))

        # توليد الدوال
        for func in spec.get("functions", []):
            code_parts.append(self.generate_function(
                function_name=func["name"],
                parameters=func.get("parameters", ""),
                docstring=func.get("docstring", ""),
                body=func.get("body", "pass")
            ))

        return "\n\n".join(code_parts)

    def validate_syntax(self, code: str) -> bool:
        """التحقق من صحة بناء الجملة (Syntax)"""
        try:
            ast.parse(code)
            return True
        except SyntaxError:
            return False
