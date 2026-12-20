# AZMY Ecosystem
v3.2.0 (`8c5217a`) — PyPI & GitHub Release. Bridge: `backbone_cli` (`available: true`). Tests: `37 passed` (Python 3.14, Termux).
Pending for v3.2.1: optional `backbone_real`, remove `mypy || true`, and audit `swarms/`, `messaging/`, `delegation/`.

## خريطة الربط مع Backbone

- الجسر الأساسي: `src/azmy/bridge/` (`contracts.py`, `backbone_adapter.py`) عبر `backbone_cli`.
- مراجع `backbone_real` (12 ملفًا في `src/`، 3 في `tests/`) تُعزل اختياريًا في `v3.2.1`.

## القيود المعروفة

- `backbone_real` غير متوفر في عدّاء CI النظيف.
- وحدات `delegation/` و`messaging/` و`swarms/` قيد التدقيق قبل التفعيل الافتراضي.
