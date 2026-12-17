"""أداة سطر الأوامر لمنظومة عزمي"""
import sys
import argparse

def main():
    parser = argparse.ArgumentParser(description="AZMY Ecosystem CLI")
    parser.add_argument("--version", "-v", action="store_true", help="عرض الإصدار")
    parser.add_argument("--test", "-t", action="store_true", help="تشغيل اختبار سريع")
    
    args = parser.parse_args()
    
    if args.version:
        print("🚀 AZMY Ecosystem v2.1.1")
        print("✅ Multi-Agent AI Framework for Arabic")
        sys.exit(0)
        
    if args.test:
        print("🧪 جاري تشغيل اختبار سريع...")
        from azmy.adapters.content_creator import VideoScriptStudioAgent
        agent = VideoScriptStudioAgent()
        result = agent.process(topic="اختبار CLI", duration="30s")
        print(f"✅ نجح الاختبار: {result.metadata['topic']}")
        sys.exit(0)
        
    parser.print_help()

if __name__ == "__main__":
    main()
