# REALITY.md — ما يعمل فعلاً

> كل رقم في هذا الملف **مُولَّد آلياً** عبر `make audit`. أي رقم لا يخرج من `make audit` **ادعاء**، ويجب حذفه.

## آخر تحديث
<!-- AUDIT-TIMESTAMP -->
- التاريخ: يُملأ آلياً
- الأمر: `make audit`

## Backbone — قياس فعلي
<!-- AUDIT-BACKBONE -->
- `find src -name '*.py' | wc -l` = ؟
- اختبارات مُجمَّعة = ؟
- اختبارات ناجحة = ؟

## ما يعمل — قابل للاستخدام
| المكوّن | الحالة | الاختبار |
|---|---|---|
| MessagingBus | ✅ | `pytest tests/test_messaging.py` |
| GitHubDelegation | ✅ | `pytest tests/test_delegation.py` |
| SwarmsManager | ✅ | `pytest tests/test_swarms.py` |

## ما لا يعمل — Known Limitations
- ❌ `env_isolation` في المتخصصات (`xfail strict`, v4.1.0)
- ❌ ...

## ما هو تجريبي
- ⚠️ `experimental/` — لا يُعتمد عليه
