# 🚀 AZMY Ecosystem | منظومة عزمي للذكاء الاصطناعي متعدد الوكلاء
![CI/CD](https://github.com/azmmy/azmy-ecosystem/actions/workflows/ci.yml/badge.svg)
![PyPI](https://img.shields.io/badge/PyPI-azmy--ecosystem-blue)
![Python](https://img.shields.io/badge/Python-3.10%20|%203.14-green)
![License](https://img.shields.io/badge/License-MIT-yellow)


![Version](https://img.shields.io/badge/Version-2.1.1-blue)
![Python](https://img.shields.io/badge/Python-3.10%20|%203.14-green)
![Tests](https://img.shields.io/badge/Tests-Passing-brightgreen)

## 🇸🇦 نظرة عامة | Overview
**منظومة عزمي (AZMY Ecosystem)** هي إطار عمل متقدم لتوليد أنظمة الذكاء الاصطناعي متعددة الوكلاء (Multi-Agent) من أهداف باللغة العربية. مصممة للعمل بكفاءة عالية حتى في البيئات محدودة الموارد مثل Android/Termux.

## ⭐ الميزات الرئيسية | Key Features
- 🧠 **توليد متعدد الوكلاء**: تدفقات عمل ذكية (router → specialist → reviewer).
- 🌍 **دعم عربي أصيل**: 5 نوى عربية متخصصة (Brain, Vision, Code, Audit, Domain).
- ⚡ **أداء فائق**: توليد أنظمة في < 50ms للـ Router.
- 🔌 **مترجمات متعددة**: دعم LangGraph, AutoGen, CrewAI, وغيرها.
- 📱 **جاهز للهاتف**: يعمل بسلاسة على Termux بدون اعتماديات خارجية ثقيلة.


## 🔗 العلاقة مع Backbone Agents

**AZMY Ecosystem** هو الواجهة التفاعلية (Interactive Runtime) لـ [Backbone Agents](https://pypi.org/project/backbone-agents/).

| المكون | الدور |
|--------|-------|
| `backbone-agents` | المحرك الأساسي: 470 ملف، 49 اختبار، 3 مترجمات، IR Layer |
| `azmy-ecosystem` | الواجهة التفاعلية: Orchestrator + 5 نوى عربية + CLI + PWA |

```bash
# تثبيت الواجهة التفاعلية (تجلب backbone-agents تلقائياً)
pip install azmy-ecosystem

# الاستخدام
azmy --version
azmy --test
```

## 📦 التثبيت | Installation
```bash
git clone https://github.com/YOUR_USERNAME/azmy-ecosystem.git
cd azmy-ecosystem
pip install -e .
```

## ⚡ الاستخدام السريع | Quick Start
```python
from azmy.adapters.content_creator import VideoScriptStudioAgent

agent = VideoScriptStudioAgent()
result = agent.process(topic="مستقبل الذكاء الاصطناعي", tone="حماسي", duration="60s")
print(result.render())
```

## 🧪 تشغيل الاختبارات | Run Tests
```bash
python -m pytest tests/ -v
```
