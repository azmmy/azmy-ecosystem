# 🚀 AZMY Ecosystem | منظومة عزمي للذكاء الاصطناعي متعدد الوكلاء

> **AZMY Ecosystem** = واجهة التشغيل التفاعلية لـ **Backbone Agents** (المحرك).

## 🇸🇦 نظرة عامة | Overview

**منظومة عزمي** إطار عمل لتوليد أنظمة الذكاء الاصطناعي متعددة الوكلاء (Multi-Agent) من أهداف باللغة العربية، يعمل بكفاءة على Termux/Android.

## ⭐ الميزات الرئيسية | Key Features

- 🧠 **توليد متعدد الوكلاء**: router → specialist → reviewer.
- 🌍 **دعم عربي أصيل**: 5 نوى (Brain, Vision, Code, Audit, Domain).
- ⚡ **أداء فائق**: توليد أنظمة في 88ms (متوسط).
- 🔌 **7 مترجمات**: LangGraph, Pydantic AI, CrewAI, AutoGen, Edge, LlamaIndex, SmolAgents.
- 📱 **جاهز للهاتف**: Termux/Android بدون اعتماديات ثقيلة.
- ✅ **29 اختباراً**: 10 E2E + 19 وحدة.

## 🔗 العلاقة مع Backbone Agents

| المكون | الدور |
|--------|-------|
| `backbone-agents` | المحرك: 470 ملف، 2623 اختباراً، 7 مترجمات |
| `azmy-ecosystem` | واجهة التشغيل: Orchestrator + 5 نوى + CLI + PWA |

## 🎯 كيف يعمل؟

```
هدف عربي → Orchestrator.process(goal) → REGISTRY[compiler].compile() → generated_graph.py
```

## 📦 التثبيت | Installation

```bash
pip install azmy-ecosystem
```

## ⚡ الاستخدام السريع | Quick Start

```python
from azmy.orchestrator import Orchestrator
orch = Orchestrator()
result = orch.process(goal="تحليل أشعة صدر", compiler="langgraph")
print(result.success)        # True
print(result.generated_files) # ['output/generated_graph.py']
```

## 🎛️ المترجمات المدعومة (7)

| المترجم | الأنماط |
|---------|---------|
| `langgraph` | router, debate, sequential |
| `pydantic_ai` | router, debate, sequential |
| `crewai` | sequential |
| `autogen` | router, sequential |
| `edge` | sequential |
| `llamaindex` | sequential |
| `smolagents` | sequential |

## 🧪 تشغيل الاختبارات

```bash
python -m pytest tests/ -v
# 29 passed
```

## 🔄 CI/CD

GitHub Actions يعمل على كل push (Python 3.10/3.11/3.12).

## 🔗 روابط

- **PyPI**: https://pypi.org/project/azmy-ecosystem/
- **GitHub**: https://github.com/azmmy/azmy-ecosystem

## 📄 الترخيص

MIT
MIT
