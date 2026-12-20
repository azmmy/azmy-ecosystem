<p align="center">
  <img src="https://img.shields.io/badge/Version-3.1.0-blue?style=for-the-badge" alt="Version">
  <img src="https://img.shields.io/badge/Python-3.10+-green?style=for-the-badge&logo=python" alt="Python">
  <img src="https://img.shields.io/badge/Build-Passing-brightgreen?style=for-the-badge" alt="Build">
  <img src="https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge" alt="License">
  <img src="https://img.shields.io/badge/Quality-9/10-orange?style=for-the-badge" alt="Quality">
</p>

# 🚀 AZMY Ecosystem | منظومة عزمي للذكاء الاصطناعي متعدد الوكلاء
<p align="center">
  <img src="https://img.shields.io/badge/Version-3.0.0-blue?style=for-the-badge" alt="Version">
  <img src="https://img.shields.io/badge/Python-3.10%2B-green?style=for-the-badge&logo=python" alt="Python">
  <img src="https://img.shields.io/badge/Build-Passing-brightgreen?style=for-the-badge" alt="Build">
  <img src="https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge" alt="License">
  <img src="https://img.shields.io/badge/Quality-9/10-orange?style=for-the-badge" alt="Quality">
</p>



> **AZMY Ecosystem** = واجهة التشغيل التفاعلية لـ **Backbone Agents** (المحرك).


## ⚡ Performance Benchmarks

Tested on Android (Termux) with Python 3.14:

| Metric | Value | Notes |
|--------|-------|-------|
| **Full Pipeline** | ~2.5s | Goal → Contract → Code → Quality Check |
| **Gemini API Call** | 2419ms | Arabic goal processing |
| **Local Code Generation** | 16ms | LangGraph compilation |
| **Quality Score** | 9/10 | Average across 5 criteria |
| **Multi-Agent Systems** | 3 agents | Router + 2 Specialists |

### Quality Breakdown (9/10 Average)
- Syntax: 10/10
- Structure: 9/10
- Completeness: 9/10
- Security: 8/10
- Efficiency: 9/10

*Note: Full pipeline includes network latency to Gemini API. Local compilation is extremely fast (16ms).*
## Architecture Overview

```mermaid
graph TD
    User[User Goal] --> Orchestrator[AZMY Orchestrator v3.0]
    Orchestrator --> Architect[Architect]
    Architect --> Compiler[Compiler - 11 Translators]
    Compiler --> Judge[Judge - Quality 9/10]
    Judge --> Output[Executable Python]
    style Orchestrator fill:#2ea44f,stroke:#fff,color:#fff
    style Judge fill:#d73a49,stroke:#fff,color:#fff
```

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

---
## 🗺️ خريطة منظومة عزمي (AZMY Ecosystem Architecture)

هذا المستودع (`azmy-ecosystem`) يعمل كنقطة تنسيق ودمج. القوة الحقيقية والمكونات السيادية توجد في مستودعات الـ **Backbone** المنفصلة، والتي تم بناؤها بمعزل تام لضمان الأمان، العزل، والاستقلالية:

| المكون السيادي | المسار المحلي | الدور | الحالة |
|---|---|---|---|
| **النواة** | `~/systems/backbone` | المحرك، المترجمات (12+)، والبنية التحتية للرسائل | ✅ SEALED (v3.13.24) |
| **المنسق** | `~/azmy-orchestrator` | ربط الطبقات ديناميكياً (`_load_pkg`)، وحلقة الإصلاح الذاتي | ✅ GOLDEN (v0.8.0) |
| **المنفذ** | `~/azmy-runtime` | بيئة التنفيذ المعزولة والآمنة (Sandbox) مع كشف بيئة Android | ✅ GOLDEN (v0.1.0) |
| **الذاكرة** | `~/azmy-learning` | محرك التعلم وقاعدة المعرفة المحلية (SQLite) لتسجيل الأنماط | ✅ GOLDEN (v0.1.0) |
| **الحارس** | `~/azmy-sentinel` | الفحص الأمني للـ AST والتحقق من بنود العقد قبل التنفيذ | ✅ GOLDEN (v0.1.0) |
| **المهندس** | `~/azmy-auto-architect` | تحويل اللغة الطبيعية إلى عقود تنفيذية مهيكلة | ✅ GOLDEN (v0.1.1) |
| **السرب** | `~/azmy-federation` | بروتوكول P2P لامركزي للاكتشاف التلقائي ومشاركة التعلم | ✅ GOLDEN (v0.1.0) |

> **ملاحظة معمارية:** يتم تحميل هذه المكونات ديناميكياً عند الحاجة عبر آليات آمنة (مثل `importlib` أو `_load_pkg`) لمنع تعارض المسارات والحفاظ على مبدأ "العزل التام" (Strict Isolation).

#### ✅ دليل نجاح التكامل (Integration Success Proof)
تم إثبات نجاح التكامل الديناميكي عبر سيناريو حقيقي:
1. استدعى `azmy-ecosystem` المنسق الأصلي (`AZMYOrchestrator`) من `~/azmy-orchestrator`.
2. قام المنسق بتوليد عقد وكود `pydantic_ai` متخصص (وكيل تصنيف قانوني ← وكيل تحليل عقود).
3. تم تنفيذ الكود المُولَّد بنجاح باستخدام مفتاح `AQ.`، وأنتج تحليلاً قانونياً بالعربية الفصحى في دورة حياة متكاملة.
> هذا يثبت أن `azmy-ecosystem` يعمل كـ "قائد أوركسترا" فعال يستدعي المكونات الأصلية المعزولة دون تكرار أو تعديل في بنيتها.

### 🧠 Multi-Core Orchestrator (v2.8.0)
تم بناء منسق أنوية متعددة ذكي يثبت قدرة النظام على:
- **اختيار النواة المناسبة ديناميكياً** (Brain/Vision/Code/Audit) بناءً على نوع الهدف
- **استعلام LearningEngine** عن أفضل نمط تاريخي قبل التنفيذ
- **تسجيل النتائج** في LearningEngine للتعلم المستقبلي
- **تنفيذ دورة حياة كاملة** (عقد ← تجميع ← تنفيذ) عبر المستودعات الأصلية المعزولة

**مثال تشغيل:**
```bash
python3 src/azmy/cli/multi_core_orchestrator.py
```

**النتيجة المثبتة:**
- اختبار طبي → نواة `brain` → نمط `hierarchical` → مترجم `langgraph`
- اختبار صورة → نواة `vision` → نمط `hierarchical` → مترجم `langgraph`
- اختبار قانوني → نواة `brain` → نمط `sequential` → مترجم `pydantic_ai` (مع توصية تعلم سابقة)

### 🛡️ Strict Enforcement & Self-Healing (v2.9.0)
تم إثبات قدرة النظام على فرض الالتزام بالمترجم المطلوب (Compiler Enforcement) وتصحيح الأخطاء ذاتياً:
- **Strict Validation:** يتم فحص الكود المُولد للتأكد من وجود بصمات المترجم المطلوب (مثل `from langgraph` أو `crewai`).
- **Auto-Correction Loop:** في حال اكتشاف انتهاك، يقوم النظام تلقائياً بإعادة الطلب مع توجيه تصحيحي إلزامي حتى 3 محاولات.
- **نتيجة الاختبار:** نجاح فوري في توليد كود يلتزم بـ `langgraph` و `crewai` دون انزلاق للمترجمات الافتراضية.

## 🏛️ الركائز الخمس (Five Strategic Pillars)

ما يجعل AZMY Ecosystem متميزاً عن الأطر العالمية:

| # | الركيزة | الوصف | المكوّن |
|---|---------|-------|---------|
| 1 | **الذكاء الحتمي عبر العقود** | توليد العقد أولاً ← الكود إسقاط | `validate_compiler_compliance` |
| 2 | **حلقة الإصلاح الذاتي** | كشف الانتهاك ← تصحيح تلقائي (3 محاولات) | `StrictHealingRunner` |
| 3 | **السيادة اللغوية** | تفكير عربي أصيل + سياق ثقافي | `azmy-reasoning/ReasoningAdapter` |
| 4 | **التعلم الاتحادي** | استعلام LearningEngine قبل كل توليد | `LearningEngine` |
| 5 | **الحارس عديم الثقة** | Zero-Trust: فحص AST + منع استيرادات خطرة | `azmy-sentinel` + `azmy-runtime` |

### إثبات الركائز 3 و 5

```bash
python3 prove_pillars_3_and_5.py
```

### العلاقة المعمارية

- **azmy-ecosystem**: الواجهة الرئيسية (32 اختباراً)
- **6 وحدات معزولة**: orchestrator, sentinel, runtime, learning, auto-architect, federation (25 اختباراً)
- **المجموع**: 57 اختباراً — كلها خضراء

---

## 🧭 خريطة الربط مع Backbone Agents

يوضّح الجدول التالي ما يستخدمه `azmy-ecosystem` فعلياً من `backbone-agents`:

| خاصية في `backbone-agents` | الحالة في `azmy-ecosystem` | المكوّن المسؤول | ملاحظة |
|----------------------------|----------------------------|-----------------|--------|
| 470 ملف / 2623 اختبار (المحرك) | ✅ مُستهلَك | `azmy-ecosystem` | 57 اختبار طبقة عليا |
| 12 مترجماً (LangGraph, CrewAI, AutoGen...) | ⚠️ غير مُعرّض | `Orchestrator` | القائمة في الواجهة |
| التوليد متعدد الوكلاء (router → specialist → reviewer) | ⚠️ غير مُعرّض | `Orchestrator` | ميزة رئيسية |
| التواصل بين الوكلاء (Messaging) | ⚠️ غير مُعرّض | `Orchestrator` | لا يُعرض كـ API |
| إدارة الفرق (Swarms) | ⚠️ غير مُعرّض | SwarmsManager | واجهة create/list |
| التفويض عبر GitHub Issues | ⚠️ غير مُعرّض | GitHubDelegation | واجهة create/list issues |

### القيود المعروفة (Limitations)

- **Swarms**: لا توجد واجهة لإدارة فرق الوكلاء بعد؛ التنفيذ داخل `Orchestrator` فقط.
- **Messaging API**: لا يوجد سطح API مفتوح لرصد رسائل الوكلاء من خارج `Orchestrator`.
- **GitHub Delegation**: التفويض عبر Issues غير مربوط بالواجهة.
- **Stats live**: أرقام `backbone-agents` (470/2623) تُعرض كبيانات ثابتة، وليست حيّة من المستودع بعد.

## جودة مثبتة (Verified Quality)

آخر تقييم (2026-12-17):

    quality: 9/10
      - syntax:       10/10
      - structure:     9/10
      - completeness:  9/10
      - security:      8/10
      - efficiency:    9/10


## ⚡ Performance Benchmarks

Tested on Android (Termux) with Python 3.14:

| Metric | Value | Notes |
|--------|-------|-------|
| **Full Pipeline** | ~2.5s | Goal → Contract → Code → Quality Check |
| **Gemini API Call** | 2419ms | Arabic goal processing |
| **Local Code Generation** | 16ms | LangGraph compilation |
| **Quality Score** | 9/10 | Average across 5 criteria |
| **Multi-Agent Systems** | 3 agents | Router + 2 Specialists |

### Quality Breakdown (9/10 Average)
- Syntax: 10/10
- Structure: 9/10
- Completeness: 9/10
- Security: 8/10
- Efficiency: 9/10

*Note: Full pipeline includes network latency to Gemini API. Local compilation is extremely fast (16ms).*

### 💻 نموذج لمخرجات النظام (Live Output Sample)

عند تشغيل الأمر: `python3 examples/medical.py`، ستكون المخرجات كالتالي:

```text
======================================================================
نظام طبي — النتائج
======================================================================
✅ نجاح: True
📊 جودة: 9/10
🤖 وكلاء: 3
   1. router | أدوات: []
   2. radiology_specialist | أدوات: ['image_analysis']
   3. general_practitioner | أدوات: ['medical_knowledge']
📦 مجمع: langgraph
📁 ملفات: ['generated_graph.py']
======================================================================
```

## 🚀 جربه الآن في دقيقة واحدة

```bash
# 1. استنساخ المستودع
git clone https://github.com/azmmy/azmy-ecosystem.git
cd azmy-ecosystem

# 2. تثبيت المتطلبات (يفضل في بيئة افتراضية)
pip install -e .

# 3. تشغيل مثال حي
python3 examples/medical.py
```
*ملاحظة: تأكد من وجود ملف `.env` يحتوي على `GOOGLE_API_KEY` في المسار `~/systems/backbone/`*
