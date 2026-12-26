"""محلل PDF الآمن (Secure PDF Analyzer) - باستخدام المكتبة القياسية فقط"""
import logging
import struct
from typing import Dict, Any

logger = logging.getLogger("backbone.multimodal.complex.pdf")

def analyze_pdf_safely(file_path: str) -> Dict[str, Any]:
    """
    تحليل آمن لملف PDF:
    - يتحقق من التوقيع (%PDF-)
    - يبحث عن مؤشرات الخطر (JavaScript, OpenAction)
    - يستخرج البيانات الوصفية الأساسية بأمان
    """
    try:
        with open(file_path, 'rb') as f:
            # 1. التحقق من توقيع PDF
            header = f.read(8)
            if not header.startswith(b'%PDF-1.'):
                return {"format": "PDF", "is_safe": False, "error": "Invalid PDF header"}
            
            version = header[5:8].decode('ascii', errors='ignore')
            
            # 2. فحص سريع لمؤشرات الخطر (بدون تحليل كامل لتجنب هجمات DoS)
            # نقرأ عينة من الملف (أول 100KB) للكشف عن الأنماط الخطرة الشائعة
            sample = f.read(100 * 1024)
            
            danger_signs = []
            if b'/JavaScript' in sample or b'/JS ' in sample:
                danger_signs.append("Contains JavaScript")
            if b'/OpenAction' in sample:
                danger_signs.append("Contains OpenAction (Auto-execution risk)")
            if b'/Launch' in sample:
                danger_signs.append("Contains Launch action (External execution risk)")
            
            is_safe = len(danger_signs) == 0
            
            # 3. محاولة استخراج عدد الصفحات تقريبياً من الـ Trailer (اختياري وبسيط)
            pages_estimate = "unknown"
            try:
                # بحث بسيط عن /Type /Pages
                if b'/Type /Pages' in sample or b'/Type/Pages' in sample:
                    pages_estimate = "present"
            except Exception:
                pass

            return {
                "format": "PDF",
                "version": version,
                "is_safe": is_safe,
                "danger_signs": danger_signs,
                "pages_estimate": pages_estimate,
                "source": "native_struct_safe_scan"
            }
            
    except Exception as e:
        logger.error(f"فشل تحليل PDF بأمان: {e}")
        return {"format": "PDF", "is_safe": False, "error": str(e)}
