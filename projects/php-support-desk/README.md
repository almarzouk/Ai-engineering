# PHP AI Support Desk

مكتب دعم صغير لمتجر، يعمل من سطر الأوامر بـ PHP 8.2 أو أحدث بلا Composer ولا إطار عمل. يستقبل رسالة عميل ويصنّفها إلى كائن `Ticket` مُتحقَّق منه، ويقرأ الطلب عبر أداة واحدة مسموحة، ويبحث عن أقرب سياسة بتشابه جيب التمام، ويمتنع عن الإجابة عندما لا يجد سياسة قريبة بما يكفي. كل طلب إلى النموذج يمر عبر `LlmClient` الذي يقبل ناقلاً قابلاً للاستبدال، ويرمي أخطاء من أنواع محددة، ويعيد المحاولة عدداً محدوداً من المرات.

```sh
php projects/php-support-desk/desk.php "Where is my order A-1001?"
php projects/php-support-desk/tests.php
```

الوضع الافتراضي يعمل بلا شبكة وبلا مفتاح: ردود مسجّلة في `datasets/php-support-desk/recordings.json` ومتجهات مخزّنة في `policies.json`. الرسائل المسجّلة أربع، وأي رسالة أخرى تطبع قائمتها.

ابدأ من `starter.php` وافحص عملك بتمرير مساره إلى الاختبارات:

```sh
DESK_FILE=projects/php-support-desk/starter.php php projects/php-support-desk/tests.php
```

الوضع الحي: اضبط `LLM_BASE_URL` و`LLM_API_KEY` و`LLM_MODEL` ثم شغّل أحد الأمرين.

```sh
php projects/php-support-desk/desk.php --ask "What is a due date on an invoice?"
php projects/php-support-desk/desk.php --live "Where is my order A-1001?"
```

الخيار `--ask` يرسل سؤالاً واحداً. الخيار `--live` يشغّل المسار الكامل، ويحتاج نموذج دردشة يدعم استدعاء الأدوات، ويحتاج `LLM_EMBEDDING_MODEL` لأنه يضمّن السياسات والرسالة بالنموذج نفسه. الاختبارات لا تستعمل الشبكة أبداً.
