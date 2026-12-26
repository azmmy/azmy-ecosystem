"""
Image Analyzer Module.
Strictly lazy-loaded. No heavy imports at module level.
"""
from typing import Dict, Any

def analyze_image(file_path: str) -> Dict[str, Any]:
    """
    Analyzes an image file and extracts basic metadata (dimensions, format).
    Lazy imports PIL to maintain core isolation.
    """
    try:
        # Lazy import
        from PIL import Image
    except ImportError:
        return {"success": False, "error": "Pillow (PIL) is not installed."}
        
    try:
        with Image.open(file_path) as img:
            return {
                "success": True,
                "file_type": "image",
                "format": img.format,
                "size": img.size,
                "mode": img.mode,
                "metadata": dict(img.info)
            }
    except Exception as e:
        return {"success": False, "error": str(e)}
