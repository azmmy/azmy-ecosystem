# حزمة `asset_intake` — وكيل الأصول الرقمية (تشغيل كسول + أنبوب معزول)

## المعمارية والمبادئ
- **التشغيل عند الطلب (Lazy / On-Demand):** تبقى `DedicatedAddonPipe` خاملة (`is_active == False`) ولا تُنشئ `AssetStore` أو قاعدة بيانات SQLite إلا عند أول طلب مسموح.
- **أنابيب استدعاء معزولة:** لكل إضافة `AddonSpec` و`pipe_id` ومساحة `workspace` وصلاحيات `allowed_actions` خاصة بها عبر `AddonPipeRegistry` لمنع التداخل أو الفوضى.
- **الأمان والتكامل:** توقيع HMAC-SHA256، منع اختراق المسارات (`..` أو المسارات المطلقة)، إزالة التكرار بـ SHA-256، وحذف آمن إلى `recycle`، مع جسر `dispatch_negotiation_message` للربط مع `backbone_agents.negotiation.secure_bus.SecureNegotiationBus`.

## المكونات
- `store.py`: تخزين SQLite + تصنيف (`image`, `audio`, `text`, `other`) + وسم (`tags`) + `recycle`.
- `bus.py`: `Envelope` و`SecureNegotiationBus` المتزامن لتوقيع والتحقق من رسائل الإضافة.
- `agent.py`: `DigitalAssetIntakeAgent` ومعالجات `save_asset`, `tag_asset`, `query_asset`, `delete_asset`.
- `lazy_pipe.py`: `AddonSpec`, `DedicatedAddonPipe`, `AddonPipeRegistry`, `build_lazy_asset_pipe`, `dispatch_negotiation_message`، و`register_lazy_pipe_with_registries`.
