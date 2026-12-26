"""مولد Markdown للوثائق (Markdown Renderer)"""
import logging
from typing import List, Dict, Any
from pathlib import Path

logger = logging.getLogger("backbone.docs.markdown_renderer")

class MarkdownRenderer:
    """يحول البيانات المستخرجة إلى وثائق Markdown منظمة"""
    
    def __init__(self, output_dir: str):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.logger = logging.getLogger("backbone.docs.markdown_renderer")
    
    def render_api_reference(self, extracted_data: List[Dict[str, Any]]) -> str:
        """توليد مرجع API شامل"""
        lines = ["# 📚 API Reference\n", "تم توليد هذا الملف تلقائياً من الكود المصدري.\n"]
        
        for module in extracted_data:
            lines.append(f"## `{module['file']}`\n")
            if module.get('docstring'):
                lines.append(f"{module['docstring']}\n")
            
            for cls in module.get('classes', []):
                lines.append(f"### Class: `{cls['name']}`\n")
                if cls.get('docstring'):
                    lines.append(f"{cls['docstring']}\n")
                
                for method in cls.get('methods', []):
                    args_str = ", ".join(method['args'])
                    lines.append(f"#### `def {method['name']}({args_str})`\n")
                    if method.get('docstring'):
                        lines.append(f"{method['docstring']}\n")
            
            for func in module.get('functions', []):
                args_str = ", ".join(func['args'])
                lines.append(f"### Function: `def {func['name']}({args_str})`\n")
                if func.get('docstring'):
                    lines.append(f"{func['docstring']}\n")
            
            lines.append("---\n")
        
        return "\n".join(lines)
    
    def save_documentation(self, extracted_data: List[Dict[str, Any]]):
        """حفظ الوثائق في ملفات منفصلة"""
        # 1. API Reference
        api_md = self.render_api_reference(extracted_data)
        api_path = self.output_dir / "API_REFERENCE.md"
        api_path.write_text(api_md, encoding='utf-8')
        self.logger.info(f"تم حفظ مرجع API في: {api_path}")
        
        # 2. Architecture Overview (ثابتة كمثال)
        arch_md = """# 🏛️ Architecture Overview

## Core Principles
1. **Security First**: Zero external dependencies in core, strict sandboxing.
2. **Zero Payload Leakage**: Monitoring and logging never expose sensitive data.
3. **Graceful Degradation**: Safe fallbacks for restricted environments (e.g., Termux).

## Modules
- `core`: Brain, state management, and runtime guards.
- `workflow_engine`: Parsing, transpiling, and secure agent generation.
- `negotiation`: HMAC-SHA256 signed bus and Contract Net Protocol.
- `multimodal`: Native media analyzers and secure sandbox execution.
- `distributed`: Secure node registry and encrypted channels.
- `deployment`: Isolated systemd and script generation.
- `interfaces`: Secure live TUI dashboard.
"""
        arch_path = self.output_dir / "ARCHITECTURE.md"
        arch_path.write_text(arch_md, encoding='utf-8')
        self.logger.info(f"تم حفظ نظرة عامة على البنية في: {arch_path}")
