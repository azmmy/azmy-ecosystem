"""محرك لوحة المراقبة الحية (Live Dashboard Core) - باستخدام curses فقط"""
import curses
import time
import logging
from .secure_reader import SecureMetricsReader

logger = logging.getLogger("backbone.interfaces.dashboard.core")

class LiveDashboard:
    def __init__(self, metrics_provider):
        self.reader = SecureMetricsReader(metrics_provider)
        self.running = True
        self.refresh_rate = 1.0  # ثانية

    def _draw_ui(self, stdscr):
        """رسم الواجهة النصية بأمان"""
        curses.curs_set(0)  # إخفاء المؤشر
        stdscr.nodelay(True) # عدم حظر الإدخال
        stdscr.timeout(int(self.refresh_rate * 1000))
        
        while self.running:
            stdscr.clear()
            height, width = stdscr.getmaxyx()
            
            # 1. العنوان
            title = "🛡️ Backbone Agents - Secure Live Monitor"
            start_x = max(0, (width // 2) - (len(title) // 2))
            stdscr.addstr(0, start_x, title, curses.A_BOLD | curses.A_UNDERLINE)
            
            # 2. جلب المقاييس الآمنة
            metrics = self.reader.get_safe_display_metrics()
            
            # 3. عرض المقاييس
            row = 3
            if "error" in metrics:
                stdscr.addstr(row, 2, f"⚠️ {metrics['error']}", curses.A_BOLD | curses.COLOR_RED)
            else:
                stdscr.addstr(row, 2, "📊 Agent Metrics (Zero Payload Leakage):", curses.A_BOLD)
                row += 2
                for key, value in metrics.items():
                    if row < height - 4:
                        display_text = f"  • {key.replace('_', ' ').title()}: {value}"
                        # قص النص إذا تجاوز عرض الشاشة
                        safe_text = display_text[:width-4]
                        stdscr.addstr(row, 2, safe_text)
                        row += 1
            
            # 4. تعليمات الخروج
            help_text = " Press 'q' or 'Q' to quit "
            start_x_help = max(0, (width // 2) - (len(help_text) // 2))
            stdscr.addstr(height - 2, start_x_help, help_text, curses.A_REVERSE)
            
            stdscr.refresh()
            
            # 5. معالجة إدخال المستخدم
            try:
                key = stdscr.getch()
                if key in (ord('q'), ord('Q')):
                    self.running = False
            except curses.error:
                pass

    def run(self):
        """تشغيل اللوحة باستخدام wrapper آمن"""
        try:
            curses.wrapper(self._draw_ui)
        except KeyboardInterrupt:
            self.running = False
            logger.info("تم إيقاف لوحة المراقبة يدوياً.")
        except Exception as e:
            logger.error(f"خطأ حرج في لوحة المراقبة: {e}")
