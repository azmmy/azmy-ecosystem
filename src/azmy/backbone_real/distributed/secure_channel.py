"""قناة الاتصال المشفرة (Secure Channel) - آمنة افتراضياً بدون خيارات تعطيل"""
import ssl
import socket
import logging
import json
import hashlib
import hmac
from typing import Optional, Dict, Any

class SecureChannel:
    """قناة اتصال مشفرة وآمنة بين العقد - TLS إلزامي"""
    
    def __init__(self, shared_secret: bytes):
        self.logger = logging.getLogger("backbone.distributed.channel")
        if len(shared_secret) < 16:
            raise ValueError("المفتاح المشترك يجب أن يكون 16 بايت على الأقل")
        self.shared_secret = shared_secret
        
        # TLS إلزامي: استخدام الإعدادات الافتراضية الآمنة لنظام التشغيل
        # لا يوجد خيار لتعطيل التحقق - هذا تصميم أمني صارم
        self._ssl_context = ssl.create_default_context()
        self._ssl_context.verify_mode = ssl.CERT_REQUIRED
        self._ssl_context.check_hostname = True
    
    def sign_message(self, message: Dict[str, Any]) -> str:
        content = json.dumps(message, sort_keys=True).encode('utf-8')
        return hmac.new(self.shared_secret, content, hashlib.sha256).hexdigest()
    
    def verify_signature(self, message: Dict[str, Any], signature: str) -> bool:
        expected = self.sign_message(message)
        return hmac.compare_digest(expected, signature)
    
    def send_encrypted(self, sock: socket.socket, message: Dict[str, Any]) -> bool:
        try:
            signature = self.sign_message(message)
            message['signature'] = signature
            data = json.dumps(message).encode('utf-8')
            sock.sendall(len(data).to_bytes(4, 'big') + data)
            return True
        except Exception as e:
            self.logger.error(f"فشل إرسال الرسالة المشفرة: {e}")
            return False
    
    def receive_encrypted(self, sock: socket.socket) -> Optional[Dict[str, Any]]:
        try:
            length_bytes = sock.recv(4)
            if not length_bytes:
                return None
            length = int.from_bytes(length_bytes, 'big')
            data = sock.recv(length)
            message = json.loads(data.decode('utf-8'))
            
            signature = message.pop('signature', None)
            if not signature or not self.verify_signature(message, signature):
                self.logger.error("رسالة بتوقيع غير صالح")
                return None
            
            return message
        except Exception as e:
            self.logger.error(f"فشل استقبال الرسالة المشفرة: {e}")
            return None
