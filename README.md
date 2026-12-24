# AZMY Ecosystem

منظومة التشغيل التفاعلية والـ CLI الخاصة بـ **Backbone Agents** (الإصدار الحالي: `v3.16.8` على `main`).

## بنية `src/azmy/` الحالية
- `adapters/`, `agents/`, `bridge/`, `cli/` + `cli.py`, `compilers/`
- `cores/` (النوى الخمس: `audit`, `brain`, `code`, `domain`, `vision`)
- `delegation/`, `kernels/`, `llm_integration/`, `messaging/`, `orchestrator/`, `swarms/`, `workflow/`
- `backbone_real` (رابط رمزي اختياري نحو `~/systems/backbone/src/backbone_agents`)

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
- الرابط الاختياري: `src/azmy/backbone_real` → `~/systems/backbone/src/backbone_agents`.
- الحزم المربوطة حالياً: `adapters`, `agents`, `bridge`, `cli`, `compilers`, `cores`, `delegation`, `kernels`, `llm_integration`, `messaging`, `orchestrator`, `swarms`, `workflow`.

## خريطة الربط مع Backbone
- الجسر الأساسي: `src/azmy/bridge/` (`contracts.py`, `backbone_adapter.py`, `capabilities.py`).
- الرابط الاختياري: `src/azmy/backbone_real` → `~/systems/backbone/src/backbone_agents`.
- الحزم المربوطة حالياً: `adapters`, `agents`, `bridge`, `cli`, `compilers`, `cores`, `delegation`, `kernels`, `llm_integration`, `messaging`, `orchestrator`, `swarms`, `workflow`.
