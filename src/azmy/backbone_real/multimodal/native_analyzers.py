"""محللات الوسائط الأصلية (Native Media Analyzers)
تستخرج البيانات الوصفية باستخدام المكتبة القياسية فقط، مع نمط التحميل الكسول الصارم للمكتبات الخارجية.
"""
import struct
import wave
import logging
from typing import Dict, Any

logger = logging.getLogger("backbone.multimodal.native_analyzers")

class LazyMediaLoader:
    """محمل كسول صارم للمكتبات الخارجية (Strict Lazy Loader)"""
    _instances = {}
    
    @classmethod
    def get_pil(cls):
        if 'pil' not in cls._instances:
            try:
                from PIL import Image
                cls._instances['pil'] = Image
            except ImportError:
                logger.warning("مكتبة Pillow غير متوفرة. سيتم الاعتماد على التحليل الأصلي فقط.")
                cls._instances['pil'] = None
        return cls._instances['pil']

    @classmethod
    def get_cv2(cls):
        if 'cv2' not in cls._instances:
            try:
                import cv2
                cls._instances['cv2'] = cv2
            except ImportError:
                logger.warning("مكتبة OpenCV غير متوفرة. سيتم الاعتماد على التحليل الأصلي فقط.")
                cls._instances['cv2'] = None
        return cls._instances['cv2']

def analyze_png_metadata(file_path: str) -> Dict[str, Any]:
    """تحليل بيانات PNG الأصلية باستخدام struct"""
    try:
        with open(file_path, 'rb') as f:
            # 1. قراءة التوقيع (8 بايتات)
            if f.read(8) != b'\x89PNG\r\n\x1a\n':
                return {"format": "PNG", "error": "Invalid signature"}
            # 2. قراءة طول chunk (4 بايتات)
            length = struct.unpack('>I', f.read(4))[0]
            # 3. قراءة نوع chunk (4 بايتات)
            chunk_type = f.read(4)
            if chunk_type == b'IHDR':
                # 4. قراءة العرض والارتفاع (4 بايتات لكل منهما)
                width = struct.unpack('>I', f.read(4))[0]
                height = struct.unpack('>I', f.read(4))[0]
                return {"format": "PNG", "width": width, "height": height, "source": "native_struct"}
    except Exception as e:
        logger.error(f"فشل تحليل PNG: {e}")
    return {"format": "PNG", "error": "Failed to parse IHDR"}

def analyze_jpeg_metadata(file_path: str) -> Dict[str, Any]:
    """تحليل بيانات JPEG الأصلية باستخدام struct"""
    try:
        with open(file_path, 'rb') as f:
            if f.read(2) != b'\xff\xd8':
                return {"format": "JPEG", "error": "Invalid SOI"}
            
            while True:
                marker = f.read(2)
                if not marker or marker[0] != 0xff:
                    break
                
                marker_type = marker[1]
                if marker_type in (0xc0, 0xc1, 0xc2): # SOF0, SOF1, SOF2
                    f.read(3) # Skip length (2) and precision (1)
                    height = struct.unpack('>H', f.read(2))[0]
                    width = struct.unpack('>H', f.read(2))[0]
                    return {"format": "JPEG", "width": width, "height": height, "source": "native_struct"}
                else:
                    length = struct.unpack('>H', f.read(2))[0]
                    f.seek(length - 2, 1) # تخطي بقية الـ chunk
    except Exception as e:
        logger.error(f"فشل تحليل JPEG: {e}")
    return {"format": "JPEG", "error": "Failed to parse SOF"}

def analyze_wav_metadata(file_path: str) -> Dict[str, Any]:
    """تحليل بيانات WAV الأصلية باستخدام wave module"""
    try:
        with wave.open(file_path, 'rb') as w:
            frames = w.getnframes()
            rate = w.getframerate()
            return {
                "format": "WAV",
                "channels": w.getnchannels(),
                "sample_rate": rate,
                "frames": frames,
                "duration_seconds": frames / rate if rate > 0 else 0,
                "source": "native_wave"
            }
    except Exception as e:
        err_msg = str(e)
        logger.error(f"فشل تحليل WAV: {err_msg}")
    return {"format": "WAV", "error": err_msg}

def analyze_mp4_metadata(file_path: str) -> Dict[str, Any]:
    """تحليل بيانات MP4 الأساسي باستخدام struct (البحث عن mvhd)"""
    try:
        with open(file_path, 'rb') as f:
            content = f.read(1024 * 1024) # قراءة أول 1MB للعثور على الـ header
            idx = content.find(b'mvhd')
            if idx > 0 and idx < len(content) - 28:
                timescale = struct.unpack('>I', content[idx+20:idx+24])[0]
                duration = struct.unpack('>I', content[idx+24:idx+28])[0]
                if timescale > 0:
                    return {
                        "format": "MP4",
                        "timescale": timescale,
                        "duration_seconds": duration / timescale,
                        "source": "native_struct"
                    }
    except Exception as e:
        logger.error(f"فشل تحليل MP4: {e}")
    return {"format": "MP4", "error": "Failed to parse mvhd or not found"}

def get_native_metadata(file_path: str, media_type: str) -> Dict[str, Any]:
    """موجه التحليل الأصلي بناءً على نوع الوسائط"""
    if media_type == "image/png":
        return analyze_png_metadata(file_path)
    elif media_type == "image/jpeg":
        return analyze_jpeg_metadata(file_path)
    elif media_type == "audio/wav":
        return analyze_wav_metadata(file_path)
    elif media_type == "video/mp4":
        return analyze_mp4_metadata(file_path)
    else:
        return {"format": "unknown", "error": "Unsupported media type for native analysis"}
