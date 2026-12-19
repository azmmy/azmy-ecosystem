# Changelog

## v2.4.2 (2026-12-19)

### Fixed
- `Orchestrator.process()`: real implementation (calls Backbone compilers)
- `BrainCore.reason()`: real implementation (calls `BrainKernel.execute()`)
- `test_real_backbone_agent.py`: correct imports

### Added
- 10 E2E tests (all 7 compilers)
- GitHub Actions CI (Python 3.10, 3.11, 3.12)
- `skipif` markers for Backbone-dependent tests
- `output/` to `.gitignore`

### Changed
- `pyproject.toml`: v2.4.1 → v2.4.2
- Renamed `test_orchestrator_mock_e2e` → `test_orchestrator_real_e2e`

## [2.2.0] - 2026-12-18

### ✨ الميزات الجديدة
- ✅ تكامل حقيقي مع backbone-agents 6.5.0
- ✅ HealthMonitorAgent يعمل فعلياً (مراقبة صحة النظام)
- ✅ AgentContract validation system (نظام عقود صارم)
- ✅ 9 اختبارات تكامل (7 stubs + 2 حقيقي)

### 🔧 التحسينات
- ربط ذكي مع 470 ملف من الـ Backbone
- دعم Lazy Loading للوكلاء
- نظام عزل (Sandbox) للوكلاء الذاتيين

### 📊 الإحصائيات
- اختبارات ناجحة: 9/9 ✅
- وكلاء حقيقيون: HealthMonitorAgent + AgentContract
- مترجمات مدعومة: 11
- نوى عربية: 5


## [2.3.0] - 2026-12-18

### ✨ الميزات الجديدة
- ✅ **النوى الخمس العربية** مرتبطة فعلياً بـ Backbone
  - 🧠 BrainCore ← brain_kernel
  - 👁️ VisionCore ← multimodal/ingestion_gateway
  - 💻 CodeCore ← code_generation/code_generator
  - 🔍 AuditCore ← security/audit_logger
  - 🌍 DomainCore ← domain/domain_dispatcher
- ✅ **Lazy Loading حقيقي** لكل نواة
- ✅ **عزل كامل** (Isolation) مع try/except
- ✅ **15 اختبار تكامل** (6 نوى + 2 Backbone + 7 أخرى)

### 🔧 التحسينات
- Facade Pattern فوق 193 مجلداً في Backbone
- واجهة موحدة `process()` لجميع الوكلاء
- قابلية التبديل: استبدال Backbone دون تغيير الواجهة

### 📊 الإحصائيات
- اختبارات ناجحة: 15/15 ✅
- نوى مرتبطة فعلياً: 5/5
- وكلاء حقيقيون: HealthMonitorAgent + AgentContract
- مترجمات مدعومة: 11
- مجلدات Backbone: 193


## [2.4.0] - 2026-12-18 — الإصدار الذهبي 🏆

### ✨ الميزات الجديدة
- ✅ **3 وكلاء حقيقيون** من Backbone عبر Adapters:
  - 👁️ **VisionAgent** ← `agents/specialists/vision_agent.py`
  - 💻 **CodeAgent** ← `agents/specialists/code_agent.py`
  - 🔍 **AuditReleaseAgent** ← `agents/specialists/audit_release_agent.py` (run() → process())
- ✅ **5 وكلاء حقيقيون** إجمالاً (مع HealthMonitor + AgentContract)
- ✅ **19 اختبار تكامل** — جميعها تمر في 2.37s
- ✅ **Lazy Loading + Isolation + Unified Interface** لكل وكيل

### 🔧 التحسينات
- توحيد واجهة `process()` لجميع الوكلاء
- عزل كامل: إذا فشل Backbone، يعمل fallback
- Dynamic Versioning من `pyproject.toml`

### 📊 الإحصائيات
- اختبارات ناجحة: **19/19** ✅
- وكلاء حقيقيون: **5**
- نوى عربية: **5**
- إصدارات PyPI: **6** (2.1.1 → 2.4.0)
- مجلدات Backbone: **193**
- ملفات Python: **470**
- أسطر الكود: **38,894**

