# AZMY Ecosystem

منظومة التشغيل التفاعلية والـ CLI الخاصة بـ **Backbone Agents** (الإصدار الحالي: `v3.16.13` على `main`).

## بنية `src/azmy/` الحالية
- `adapters/`, `agents/`, `bridge/`, `cli/` + `cli.py`, `compilers/`
- `cores/` (النوى الخمس: `audit`, `brain`, `code`, `domain`, `vision`)
- `delegation/`, `kernels/`, `llm_integration/`, `messaging/`, `orchestrator/`, `swarms/`, `workflow/`
- `backbone_real` (مُضمَّن كملفات عادية داخل `src/azmy/backbone_real` في إصدار 3.17.7 بدون روابط رمزية)

## أمان وحدود `azmy swarm`
- `--bus-secret-file`: تحقق من وجود الملف، حد `4096` بايت، وصحة `base64`.
- `--max-bytes`: فحص حجم الحمولة قبل الإرسال.
- أكواد الخروج: `2` (التحقق/الحدود/الملفات و`MessageTooLarge`) و`1` (`ResultRejected`).

## الاختبارات
- `python3 -m pytest tests/test_cli.py -k "swarm" -v -W ignore::DeprecationWarning`
- `black --check src/azmy tests azmy-web tests/web`
- `python3 -m pytest -q -W ignore::DeprecationWarning`

## خريطة الربط مع Backbone
- الجسر الأساسي: `src/azmy/bridge/` (`contracts.py`, `backbone_adapter.py`, `capabilities.py`).
- الحزمة المدمجة: `src/azmy/backbone_real` (494 إدخالاً في wheel الإصدار 3.17.7 مع fallback لاستيراد `backbone_agents`).
- الحزم المربوطة حالياً: `adapters`, `agents`, `bridge`, `cli`, `compilers`, `cores`, `delegation`, `kernels`, `llm_integration`, `messaging`, `orchestrator`, `swarms`, `workflow`.

## القيود المعروفة
- الغالبية العظمى من وحدات `backbone_agents` (أكثر من 75 حزمة/وحدة مثل `security` و`sandbox` و`workflow_engine`) غير مكشوفة بعد في `azmy`.
- يتم التحقق من وجود `azmy/backbone_real/__init__.py` وخلو الـ wheel من الروابط الرمزية عبر حارس النشر في `publish-pypi.yml`، مع استبعاد المسار من `black`.
### Security Adapter (`azmy.security`)

- **Lazy isolation:** Importing `azmy.security` does not eagerly load `azmy.backbone_real` or `azmy.backbone_real.security`.
- **Fallback behavior:** `load_security_adapter(allow_fallback=True)` returns an unavailable adapter (`available=False`) when `backbone_real.security` is absent; `allow_fallback=False` raises `SecurityUnavailableError`.
- **CLI diagnostics:** Run `azmy security status [--json] [--strict]` (exit code `2` in `--strict` mode when unavailable) without affecting `azmy swarm` tests or `src/azmy/bridge/` coverage.

### Backbone Diagnostics (`sandbox` & `workflow`)

Lazy adapters isolate optional Backbone components until invoked, and support JSON output and strict exit code `2` when unavailable:

- `azmy sandbox status [--json] [--strict]` — inspects `azmy.sandbox` (`load_sandbox_adapter`)
- `azmy workflow status [--json] [--strict]` — inspects `azmy.workflow_engine` (`load_workflow_engine_adapter`)
