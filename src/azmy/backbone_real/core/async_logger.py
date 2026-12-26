"""معالج السجلات غير المتزامن (Async Logger)
يستخدم QueueHandler لمنع عمليات كتابة السجلات (I/O) من حظر حلقة الأحداث الرئيسية.
"""
import logging
import logging.handlers
import queue
import threading

class AsyncLoggerSetup:
    _initialized = False
    _listener = None

    @classmethod
    def setup(cls, log_level=logging.INFO):
        if cls._initialized:
            return
            
        # إنشاء طابور للسجلات
        log_queue = queue.Queue(-1)
        
        # معالج يكتب من الطابور إلى الملف/الطرفية في خلفية منفصلة
        cls._listener = logging.handlers.QueueListener(
            log_queue,
            logging.StreamHandler(), # يمكن استبداله بـ FileHandler في الإنتاج
            respect_handler_level=True
        )
        cls._listener.start()
        
        # تطبيق المعالج غير المتزامن على الجذر (Root Logger)
        queue_handler = logging.handlers.QueueHandler(log_queue)
        root_logger = logging.getLogger()
        root_logger.setLevel(log_level)
        
        # إزالة المعالجات القديمة لتجنب التكرار
        root_logger.handlers.clear()
        root_logger.addHandler(queue_handler)
        
        cls._initialized = True
        logging.getLogger("backbone.core.async_logger").info("تم تفعيل تسجيل السجلات غير المتزامن بنجاح.")

    @classmethod
    def shutdown(cls):
        if cls._listener:
            cls._listener.stop()
            cls._initialized = False
