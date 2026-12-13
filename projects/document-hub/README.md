# Intelligent Business Document Hub

## 1. فهرسة ملفات نصية

من جذر المستودع شغّل:

```sh
python3 projects/document-hub/hub.py datasets/documents
```

ينتج الأمر بيانات وصفية ويحسب بصمة كل ملف. احتفظ ببصمة العينة لتسجيلها في الخطوة التالية.

## 2. تخزين البيانات الوصفية عبر FastAPI

من جذر المستودع، أنشئ بيئة افتراضية وثبّت التبعيات:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r projects/document-hub/requirements.txt
HUB_DATABASE=hub.db HUB_TENANT=office .venv/bin/python -m uvicorn api:create_app --factory --app-dir projects/document-hub
```

افتح [واجهة الاختبار المحلية](http://127.0.0.1:8000/docs)، ثم أرسل POST إلى `/documents` بهذه الحمولة:

```json
{
  "id": "D-1",
  "title": "Returns policy",
  "sha256": "ec774f6120dd4ec06ccbef7ee335302ecaad9245546f3ee3d8c858b99d114051"
}
```

يجب أن يعيد الطلب 201 وقيمة Location لمسار المستند. اقرأ المسار واستأنف القراءة بعد إعادة تشغيل الخادم على نفس الملف. كرر الإنشاء في نفس النطاق وتوقع 409. يضيف الترحيل حالة pending إلى السجلات السابقة ويحفظ إصدار المخطط.

النطاق في هذا المختبر إعداد ثابت لكل نسخة من التطبيق. شغّل نسخة محلية ثانية على منفذ آخر مع `HUB_TENANT=warehouse` والملف نفسه لتجربة العزل. تعمل مصادقة المستخدمين في خطوة مستقلة من المشروع. يبقى المختبر على عنوان loopback.

```sh
.venv/bin/python -m unittest discover -s projects/document-hub -v
```
