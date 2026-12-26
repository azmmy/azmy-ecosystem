"""محلل ملفات Office الآمن (Secure Office Analyzer) - باستخدام zipfile فقط"""
import logging
import zipfile
from typing import Dict, Any

logger = logging.getLogger("backbone.multimodal.complex.office")

# قوائم الملفات المحظورة التي تشير إلى وجود Macros أو محتوى خطير (جميعها بأحرف صغيرة للمقارنة الآمنة)
DANGEROUS_OFFICE_PATTERNS = [
    'vbaproject.bin',       # Excel/Word Macros
    'macros.bin',
    'activex/',             # ActiveX controls
    'embeddings/oleobject', # OLE embeddings (can execute code)
    '_rels/.bin'            # Binary relationships
]

def analyze_office_safely(file_path: str) -> Dict[str, Any]:
    """
    تحليل آمن لملفات OOXML (DOCX, XLSX, PPTX):
    - يتحقق من أنها ملف ZIP صالح
    - يتحقق من وجود [Content_Types].xml
    - يرفض الملف فوراً إذا احتوى على Macros أو OLE objects
    """
    try:
        # 1. التحقق من أنه ملف ZIP صالح (مكتبة قياسية)
        if not zipfile.is_zipfile(file_path):
            return {"format": "Office", "is_safe": False, "error": "Not a valid ZIP file"}
        
        danger_signs = []
        file_count = 0
        has_content_types = False
        
        with zipfile.ZipFile(file_path, 'r') as zf:
            file_list = zf.namelist()
            file_count = len(file_list)
            
            for name in file_list:
                name_lower = name.lower()
                
                # التحقق من الملف الأساسي
                if name_lower == '[content_types].xml':
                    has_content_types = True
                
                # التحقق من الأنماط الخطرة (مقارنة آمنة غير حساسة لحالة الأحرف)
                for pattern in DANGEROUS_OFFICE_PATTERNS:
                    if pattern in name_lower:
                        danger_signs.append(f"Suspicious file: {name}")
                        break
        
        is_safe = len(danger_signs) == 0 and has_content_types
        
        # تحديد النوع بناءً على وجود ملفات محددة
        doc_type = "Unknown Office"
        if any('word/' in n.lower() for n in file_list):
            doc_type = "DOCX"
        elif any('xl/' in n.lower() for n in file_list):
            doc_type = "XLSX"
        elif any('ppt/' in n.lower() for n in file_list):
            doc_type = "PPTX"

        return {
            "format": doc_type,
            "is_safe": is_safe,
            "danger_signs": danger_signs,
            "file_count": file_count,
            "has_content_types": has_content_types,
            "source": "native_zipfile_safe_scan"
        }
        
    except zipfile.BadZipFile:
        return {"format": "Office", "is_safe": False, "error": "Corrupted or invalid ZIP structure"}
    except Exception as e:
        logger.error(f"فشل تحليل ملف Office بأمان: {e}")
        return {"format": "Office", "is_safe": False, "error": str(e)}
