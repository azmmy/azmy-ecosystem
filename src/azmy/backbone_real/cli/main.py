"""نقطة الدخول الرئيسية لـ CLI (مُصلَح)."""
from __future__ import annotations
import argparse
import sys
from typing import List, Optional

from .commands.status import cmd_status
from .commands.agents import cmd_agents
from .commands.logs import cmd_logs
from .commands.metrics import cmd_metrics
from .commands.generate import cmd_generate
from .commands.serve import cmd_serve
from .commands.run import cmd_run
from .commands.cache import cmd_cache


DEFAULT_API_URL = "http://127.0.0.1:8000"


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bba",
        description="Backbone Agents CLI — إدارة ومراقبة النظام",
    )
    subparsers = parser.add_subparsers(dest="command", help="الأوامر المتاحة")
    
    # parent parser للخيارات العامة
    parent = argparse.ArgumentParser(add_help=False)
    parent.add_argument("--api-url", default=DEFAULT_API_URL, help="عنوان API Gateway")
    parent.add_argument("--token", default=None, help="Bearer token")
    
    subparsers.add_parser("status", parents=[parent], help="عرض حالة النظام")
    subparsers.add_parser("agents", parents=[parent], help="عرض قائمة الوكلاء")
    
    logs_parser = subparsers.add_parser("logs", parents=[parent], help="عرض آخر التتبعات")
    logs_parser.add_argument("--limit", type=int, default=20, help="عدد التتبعات")
    
    metrics_parser = subparsers.add_parser("metrics", parents=[parent], help="مقاسات وكيل محدد")
    metrics_parser.add_argument("agent_id", help="معرف الوكيل")
    
    cache_parser = subparsers.add_parser("cache", help="إحصائيات ومسح Semantic Cache")
    cache_parser.add_argument("action", nargs="?", default="stats", choices=["stats", "clear", "list"], help="الإجراء")

    run_parser = subparsers.add_parser("run", help="تشغيل وكيل مُولَّد عبر serve")
    run_parser.add_argument("agent_name", help="اسم الوكيل (مثل TradingAgent)")
    run_parser.add_argument("--input", default="{}", help="مدخل JSON")
    run_parser.add_argument("--task", default="analyze", help="المهمة")
    run_parser.add_argument("--api-url", default="http://127.0.0.1:8000", help="عنوان API")
    run_parser.add_argument("--token", default=None, help="Bearer token")

    serve_parser = subparsers.add_parser("serve", help="تشغيل كل الخدمات في عملية واحدة")
    serve_parser.add_argument("--port", type=int, default=8080, help="منفذ Dashboard")
    serve_parser.add_argument("--api-port", type=int, default=8000, help="منفذ API")

    gen_parser = subparsers.add_parser("generate", help="إنشاء وكيل جديد")
    gen_parser.add_argument("name", help="اسم الوكيل")
    gen_parser.add_argument("--capabilities", default="", help="القدرات")
    
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = create_parser()
    args = parser.parse_args(argv)
    
    if not args.command:
        parser.print_help()
        return 1
    
    try:
        api_url = getattr(args, "api_url", DEFAULT_API_URL)
        token = getattr(args, "token", None)
        
        if args.command == "status":
            return cmd_status(api_url, token)
        elif args.command == "agents":
            return cmd_agents(api_url, token)
        elif args.command == "logs":
            return cmd_logs(api_url, args.limit, token)
        elif args.command == "metrics":
            return cmd_metrics(api_url, args.agent_id, token)
        elif args.command == "serve":
            return cmd_serve(args.port, args.api_port)
        elif args.command == "cache":
            return cmd_cache(args.action)
        elif args.command == "run":
            return cmd_run(args.agent_name, args.api_url, args.token, args.input, args.task)
        elif args.command == "generate":
            return cmd_generate(args.name, args.capabilities)
        else:
            parser.print_help()
            return 1
    except KeyboardInterrupt:
        print("\n⚠️ Interrupted.")
        return 130
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
