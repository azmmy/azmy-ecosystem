"""
نقطة الدخول القياسية لتشغيل الحزمة كوحدة نمطية.
يسمح بتشغيل: python -m backbone_agents
"""
try:
    from backbone_agents.cli_v4 import main
except ModuleNotFoundError:
    from azmy.backbone_real.cli_v4 import main

if __name__ == "__main__":
    main()
