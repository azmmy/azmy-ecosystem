# AZMY Ecosystem
v3.2.0 (`8c5217a`) — PyPI & GitHub Release. Bridge: `backbone_cli` (`available: true`). Tests: `37 passed` (Python 3.14, Termux).
Pending for v3.2.1: optional `backbone_real`, remove `mypy || true`, and audit `swarms/`, `messaging/`, `delegation/`.

## بنية `src/azmy/` الفعلية

المجلدات الحالية تحت `src/azmy/` (دورة `3.2.2`):

- `adapters/`
- `agents/`
- `bridge/` (`__init__.py`, `backbone_adapter.py`, `contracts.py`)
- `cli/`
- `compilers/`
- `cores/`
- `orchestrator/`
- `utils/`

ملاحظة: الوحدات المستقلة `delegation/` و`messaging/` و`swarms/` غير موجودة بعد كحزم مستقلة تحت `src/azmy/`.

## خريطة الربط مع Backbone

- الجسر الأساسي: `src/azmy/bridge/` (`contracts.py`, `backbone_adapter.py`) عبر `backbone_cli`.
- مراجع `backbone_real` (12 ملفًا في `src/`، 3 في `tests/`) تُعزل اختياريًا في `v3.2.1`.

## القيود المعروفة

- الوحدات `delegation/` و`messaging/` و`swarms/` غير موجودة بعد في `src/azmy/` (مؤجلة لما بعد `v3.2.1` ضمن دورة `3.2.2`).

- `backbone_real` غير متوفر في عدّاء CI النظيف.

## الأرقام الحية من Backbone

| المكوّن | العدد |
|---|---:|
| Compilers | 10 |
| Framework Adapters | 3 |
| خلفيات فريدة | 11 |
| Specialists | 33 |
| Kernels | 5 |
| Modules | 13/13 |
| source | `env` |
