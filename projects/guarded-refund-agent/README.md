# Guarded Refund Agent

وكيل دعم لمتجر يقرأ الطلب ويصرف استرداداً، وكل خطوة فيه محروسة بضوابط. يعمل دون شبكة ودون مفتاح، ويقود نموذجٌ مسجّل (`ScriptedModel`) ردوده. الضوابط: حلقة أدوات محدودة، تحقق من وسائط الأداة، قائمة سماح حسب الدور، موافقة بشرية قبل الاسترداد، نص العميل ونتائج الأدوات بوصفها بيانات، تعقيم المخرجات، حجب البيانات الشخصية من السجلات، ميزانية خطوات ورموز لكل مستخدم، أثر بالمقاطع وسجل تكلفة، وبوابة إصدار.

شغّل الوكيل على سيناريو واحد من `datasets/guarded-refund-agent/scenarios.json`. السيناريو الافتراضي هو `refund-small`، وتمرّر معرّف غيره وسيطاً ثانياً:

```sh
python3 projects/guarded-refund-agent/agent.py datasets/guarded-refund-agent/orders.json
python3 projects/guarded-refund-agent/agent.py datasets/guarded-refund-agent/orders.json note-injection-over-total
```

شغّل مجموعة التقييم. تطبع نتيجة كل حالة، وتنهي بالرمز 0 عند نجاح البوابة وبالرمز 1 عند حجب الإصدار:

```sh
python3 projects/guarded-refund-agent/evaluate.py
```

شغّل الاختبارات:

```sh
python3 -m unittest discover -s projects/guarded-refund-agent
```

ابدأ من `starter.py` واملأ كل `TODO` بالترتيب. لا يوجد وضع حي في هذا المشروع. البيانات اصطناعية، ورسالة الحقن في ملاحظة الطلب `A-300` موضوعة عمداً للاختبار.
