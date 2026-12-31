"""منقح الكود الذكي: يزيل بقايا JavaScript ويحول الكود إلى Python قاطع"""
import re

class CodeRefiner:
    """منقح الكود الذكي"""

    def refine(self, code: str) -> str:
        refined = code

        # 1. تحويل دالة isValid إلى Python مع الحفاظ على المحاذاة (Indentation) الأصلية
        is_valid_pattern = r'(\s*)function\s+_?isValid\s*\(\s*(\w+)\s*,\s*(\w+)\s*,\s*(\w+)\s*\)\s*\{[^}]*\}'
        if re.search(is_valid_pattern, refined, flags=re.DOTALL):
            def replacer(match):
                indent, v, mn, mx = match.groups()
                return (
                    f"{indent}def _is_valid({v}, {mn}, {mx}):\n"
                    f"{indent}    return isinstance({v}, (int, float)) "
                    f"and {v} >= {mn} and {v} <= {mx}"
                )
            refined = re.sub(is_valid_pattern, replacer, refined, flags=re.DOTALL)

        # استبدال جميع استدعاءات isValid بـ _is_valid
        refined = refined.replace('isValid', '_is_valid')

        # 2. تحسين العوامل المنطقية
        refined = refined.replace('&&', 'and')
        refined = refined.replace('||', 'or')
        refined = re.sub(r'!\s*([a-zA-Z_]\w*)', r'not \1', refined)

        # 3. تحسين كتل if: استبدال ) { بـ ):
        refined = re.sub(r'\)\s*\{', '):', refined)
        # إزالة أقواس الإغلاق المنعزلة
        refined = re.sub(r'^\s*\}\s*$', '', refined, flags=re.MULTILINE)

        # 4. تحسين الكائنات (Dictionaries)
        reserved = {
            'def', 'class', 'return', 'if', 'else', 'for', 'while',
            'import', 'from', 'as', 'not', 'and', 'or', 'is', 'in',
            'lambda', 'True', 'False', 'None',
        }
        def replace_key(match):
            key = match.group(1)
            if key in reserved:
                return match.group(0)
            return f'"{key}":'
        refined = re.sub(r'(?<=[\{\n,])\s*([a-zA-Z_]\w*)\s*:', replace_key, refined)

        # 5. إزالة الفواصل المنقوطة الزائدة
        refined = re.sub(r';\s*$', '', refined, flags=re.MULTILINE)

        # 6. تنظيف الأسطر الفارغة المتعددة
        refined = re.sub(r'\n\s*\n\s*\n', '\n\n', refined)

        return refined
