"""محول كود JavaScript (من n8n Function Nodes) إلى Python آمن"""
import re
from dataclasses import dataclass

@dataclass
class TranspiledCode:
    original_code: str
    python_code: str
    warnings: list

    @property
    def is_safe(self) -> bool:
        return len(self.warnings) == 0

class CodeTranspiler:
    DANGEROUS_PATTERNS = [
        ("eval(", "استخدام eval() خطير جداً"),
        ("exec(", "استخدام exec() خطير جداً"),
        ("require(", "استخدام require() يتطلب اعتماديات خارجية"),
        ("process.env", "الوصول لمتغيرات البيئة يجب أن يكون عبر Secure Vault")
    ]

    def __init__(self):
        self.warnings = []

    def transpile(self, js_code: str) -> TranspiledCode:
        self.warnings = []
        self._check_dangerous_patterns(js_code)

        py_code = js_code

        # 1. تحويل $json.body إلى data
        py_code = re.sub(r"\$json\.body", "data", py_code)

        # 2. تحويل $json.field إلى data["field"]
        py_code = re.sub(r'\$json\.(\w+)', r'data["\1"]', py_code)

        # 3. تحويل data.field إلى data["field"] (مهم!)
        py_code = re.sub(r'data\.(\w+)', r'data["\1"]', py_code)

        # 4. تحويل typeof x === 'number' إلى isinstance
        py_code = re.sub(
            r"typeof\s+(\w+(?:\[\"[^\"]+\"\])?)\s*===\s*'number'",
            r"isinstance(\1, (int, float))",
            py_code,
        )

        # 5. تحويل Math.round(x * 10) / 10 إلى round(x, 1)
        # يتعامل مع data["field"] و var العادي
        py_code = re.sub(r"Math\.round\s*\(\s*([^)]+)\s*\*\s*(\d+)\s*\)\s*/\s*\2", r"round(\1, 1)", py_code)

        # 6. تحويل new Date(x).toISOString()
        py_code = re.sub(
            r"new\s+Date\s*\(\s*([^)]+)\s*\)\.toISOString\(\)",
            r"datetime.fromisoformat(\1.replace('Z', '+00:00')).isoformat()",
            py_code,
        )

        # 7. تحويل throw new Error
        py_code = re.sub(r"throw\s+new\s+Error\s*\(\s*'([^']+)'\s*\)", r"raise ValueError('\1')", py_code)

        # 8. تحويل const إلى متغيرات عادية
        py_code = re.sub(r"const\s+(\w+)\s*=", r"\1 =", py_code)

        # 9. تحويل return [{json: x}] إلى return x
        py_code = re.sub(r"return\s*\[\s*\{\s*json:\s*(\w+)\s*\}\s*\]", r"return \1", py_code)

        # بناء الكود النهائي
        imports = "from dataclasses import dataclass\nfrom datetime import datetime, timezone\n\n"
        wrapper = "def process_sensor_data(data: dict) -> dict:\n    \"\"\"معالجة بيانات المستشعر (محول من n8n)\"\"\"\n"
        indented = "\n".join("    " + line for line in py_code.split("\n"))

        return TranspiledCode(
            original_code=js_code,
            python_code=imports + wrapper + indented,
            warnings=self.warnings
        )

    def _check_dangerous_patterns(self, code: str):
        for pattern, warning in self.DANGEROUS_PATTERNS:
            if pattern in code:
                self.warnings.append(f"⚠️ {warning}")
