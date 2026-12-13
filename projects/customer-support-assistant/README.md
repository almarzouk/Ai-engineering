# AI Customer Support Assistant

النسخة الأولى من مشروع مستقل لخدمة الدعم. يعمل الاختبار على طلبات اصطناعية ومخطط محلي محدود يقبل عبارة مثل `status A-1`. يمتنع التطبيق عند غياب الدليل أو محاولة استعمال أداة غير مسموحة.

```sh
python3 -m pip install -r projects/customer-support-assistant/requirements.txt
python3 -m uvicorn app:create_app --factory --app-dir projects/customer-support-assistant
python3 -m unittest discover -s projects/customer-support-assistant
```

أرسل `POST /ask` مع `{"text":"status A-1"}`. جرّب B-2 الذي ينتمي إلى حساب مختبر آخر، وافحص أنه يعيد نفس حالة الطلب المجهول. تأتي هوية الحساب من إعداد تشغيل المختبر. يحتاج تشغيل النموذج الحقيقي واختبار تدفق الردود وربط التطبيق بهوية مستخدم فعلية إلى جولات منفصلة.
