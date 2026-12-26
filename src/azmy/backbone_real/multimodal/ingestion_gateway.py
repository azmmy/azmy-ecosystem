"""بوابة الاستيعاب الآمن للوسائط (Secure Media Ingestion Gateway)
تتحقق من بصمة الملف (Magic Bytes) وحجمه قبل السماح بالمعالجة لمنع الملفات الخبيثة.
"""
import os
import logging
from dataclasses import dataclass
from enum import Enum
from typing import Optional

class MediaType(str, Enum):
    IMAGE_PNG = "image/png"
    IMAGE_JPEG = "image/jpeg"
    AUDIO_WAV = "audio/wav"
    VIDEO_MP4 = "video/mp4"
    UNKNOWN = "unknown"

@dataclass
class MediaAnalysis:
    media_type: MediaType
    size_bytes: int
    is_safe: bool
    reason: str = ""

class IngestionGateway:
    """بوابة تتحقق من بصمة الملف وحجمه قبل السماح بالمعالجة"""
    
    MAGIC_BYTES = {
        MediaType.IMAGE_PNG: b'\x89PNG\r\n\x1a\n',
        MediaType.IMAGE_JPEG: b'\xff\xd8\xff',
        MediaType.AUDIO_WAV: b'RIFF',
        MediaType.VIDEO_MP4: b'\x00\x00\x00',
    }
    
    # حد أقصى للحجم لمنع هجمات استنفاد التخزين (50 MB)
    MAX_FILE_SIZE_BYTES = 50 * 1024 * 1024
    
    def __init__(self):
        self.logger = logging.getLogger("backbone.multimodal.ingestion")
    
    def analyze_file(self, file_path: str) -> MediaAnalysis:
        if not os.path.exists(file_path):
            return MediaAnalysis(MediaType.UNKNOWN, 0, False, "File not found")
            
        size = os.path.getsize(file_path)
        if size > self.MAX_FILE_SIZE_BYTES:
            return MediaAnalysis(MediaType.UNKNOWN, size, False, "File exceeds maximum safe size limit")
            
        if size == 0:
            return MediaAnalysis(MediaType.UNKNOWN, 0, False, "Empty file")
            
        with open(file_path, 'rb') as f:
            header = f.read(32)
            
        detected_type = MediaType.UNKNOWN
        for m_type, magic in self.MAGIC_BYTES.items():
            if header.startswith(magic):
                detected_type = m_type
                # تحقق إضافي لـ WAV (يحتاج RIFF ثم WAVE في أول 12 بايت)
                if m_type == MediaType.AUDIO_WAV and b'WAVE' not in header[:12]:
                    detected_type = MediaType.UNKNOWN
                # تحقق إضافي لـ MP4 (يحتوي على ftyp في البايتات الأولى)
                if m_type == MediaType.VIDEO_MP4 and b'ftyp' not in header[:32]:
                    detected_type = MediaType.UNKNOWN
                break
                
        if detected_type == MediaType.UNKNOWN:
            return MediaAnalysis(MediaType.UNKNOWN, size, False, "Unknown or potentially malicious file signature")
            
        return MediaAnalysis(detected_type, size, True, "Valid media signature")
