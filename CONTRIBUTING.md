# المساهمة في AZMY Ecosystem | Contributing

هذا المشروع بُني بالكامل على هاتف Android عبر Termux.

## ابدأ | Quick Start
```bash
git clone https://github.com/azmmy/azmy-ecosystem.git
cd azmy-ecosystem
pip install -e .
azmy --status
python -m pytest tests/ -v
```

## قبل الرفع | Before Push
- azmy --status يعرض 5/5 نوى | 5/5 وكلاء
- pytest يمر بالكامل
- الـ CI أخضر (استخدم skipif لما لا يُختبر على CI)

## نمط الـ Commits
feat: ميزة | fix: إصلاح | docs: توثيق | test: اختبار | chore: صيانة

## المبادئ الهندسية
1. العقد هو المصدر الوحيد للحقيقة — لا أرقام ثابتة
2. Lazy Loading + Isolation — لا استيراد إلا عند الحاجة
3. الصدق على الـ CI — تخطٍّ واضح أفضل من أخضر كاذب
4. واجهة موحدة — process() للجميع

## البنية | Architecture
src/azmy/adapters/  محولات الوكلاء
src/azmy/cores/     النوى الخمس العربية
src/azmy/orchestrator/  المنسق
src/azmy/backbone_real/ symlink للـ Backbone
