# 🚀 AZMY Ecosystem | منظومة عزمي للذكاء الاصطناعي متعدد الوكلاء

> **AZMY Ecosystem** = واجهة التشغيل التفاعلية لـ **Backbone Agents** (المحرك).

## 🇸🇦 نظرة عامة | Overview

**منظومة عزمي** إطار عمل لتوليد أنظمة الذكاء الاصطناعي متعددة الوكلاء (Multi-Agent) من أهداف باللغة العربية، يعمل بكفاءة على Termux/Android.

## ⭐ الميزات الرئيسية | Key Features

- 🧠 **توليد متعدد الوكلاء**: router → specialist → reviewer.
- 🌍 **دعم عربي أصيل**: 5 نوى (Brain, Vision, Code, Audit, Domain).
- ⚡ **أداء فائق**: توليد أنظمة في 88ms (متوسط).
- 🔌 **12 مترجماً**: LangGraph, Pydantic AI, CrewAI, AutoGen, Edge, LlamaIndex, SmolAgents.
- 📱 **جاهز للهاتف**: Termux/Android بدون اعتماديات ثقيلة.
- ✅ **32 اختباراً**: 10 E2E + 19 وحدة.

## 🔗 العلاقة مع Backbone Agents

| المكون | الدور |
|--------|-------|
| `backbone-agents` | المحرك: 470 ملف، 2623 اختباراً، 12 مترجماً |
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

## 🎛️ المترجمات المدعومة (12)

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
# 32 passed
```

## 🔄 CI/CD

GitHub Actions يعمل على كل push (Python 3.10/3.11/3.12).

## 🔗 روابط

- **PyPI**: https://pypi.org/project/azmy-ecosystem/
- **GitHub**: https://github.com/azmmy/azmy-ecosystem

## 📄 الترخيص

MIT

---
### 📌 ملاحظات الإصدار v2.6.0 (تحديث صادق)

- ✅ **دعم مفاتيح Google AI Studio الحديثة (AQ.)**: تم إصلاح `GeminiProvider` ليستخدم الـ Header الصحيح (`x-goog-api-key`) والنموذج المتاح فعلياً (`gemini-3.1-flash-lite`) بدلاً من النماذج المحذوفة.
- ✅ **ثبات الاختبارات**: جميع الاختبارات الـ 32 تمر بنجاح، بما في ذلك اختبارات الـ E2E للمترجمات.
- ⚠️ **توضيح معماري**: هذا المستودع (`azmy-ecosystem`) يركز على تنسيق الـ LLM والربط مع الـ Backbone. مكونات التنفيذ المعزول (`Runtime`) والتعلم (`Learning Engine`) موجودة كمستودعات منفصلة ومستقلة (`~/azmy-runtime`, `~/azmy-learning`) لضمان العزل والأمان، ولا يتم تكرارها هنا.
