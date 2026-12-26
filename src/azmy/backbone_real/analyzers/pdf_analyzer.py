"""
PDF Analyzer Module.
Strictly lazy-loaded. No heavy imports at module level.
"""
from typing import Dict, Any

def analyze_pdf(file_path: str) -> Dict[str, Any]:
    """
    Analyzes a PDF file and extracts basic metadata and text length.
    Lazy imports pypdf to maintain core isolation.
    """
    try:
        # Lazy import
        from pypdf import PdfReader
    except ImportError:
        try:
            # Fallback to PyPDF2 if pypdf is not available
            from PyPDF2 import PdfReader
        except ImportError:
            return {"success": False, "error": "Neither pypdf nor PyPDF2 is installed."}
            
    try:
        reader = PdfReader(file_path)
        num_pages = len(reader.pages)
        
        text_snippet = ""
        if num_pages > 0:
            text_snippet = reader.pages[0].extract_text()[:500]
            
        return {
            "success": True,
            "file_type": "pdf",
            "num_pages": num_pages,
            "text_snippet": text_snippet,
            "metadata": dict(reader.metadata) if reader.metadata else {}
        }
    except Exception as e:
        return {"success": False, "error": str(e)}
