# Applied AI Engineering Academy

أكاديمية ثابتة باللغة العربية واتجاه RTL، مبنية بـ HTML وCSS وJavaScript وJSON. يشغّل المتعلم أمثلة Python محلياً. راجع [حالة المحتوى](CONTENT_STATUS.md) لمعرفة نطاق النسخة.

## التشغيل

من جذر المشروع، شغّل:

```sh
python3 -m http.server 8000
```

افتح [الأكاديمية محلياً](http://localhost:8000). البحث متاح بزر البحث أو Control+K وCommand+K. تجد تصدير تقدمك واستيراده في الإعدادات. يحتفظ كل متصفح بنسخته المحلية.

## التأليف والتحقق

حرّر `scripts/chapters/core.txt` و`scripts/chapters/exercises.txt`، ثم شغّل:

```sh
python3 scripts/author.py
python3 scripts/validate.py
python3 -m unittest discover -s projects/business-data-processor
python3 -m unittest discover -s projects/document-hub -p test_hub.py
```

لتشغيل جميع الأمثلة بما فيها MCP ضمن التحقق، ثبّت التبعيات في بيئة افتراضية باستعمال Python 3.12 ثم مرّر مسار مفسرها إلى سكربت التحقق. يتطلب أول استعمال لـ tiktoken تنزيل بيانات الترميز العامة:

```sh
python3.12 -m venv .venv
for requirements in examples/*/requirements.txt; do
  .venv/bin/python -m pip install -r "$requirements" || exit 1
done
ACADEMY_EXAMPLE_PYTHON=.venv/bin/python python3 scripts/validate.py
.venv/bin/python -m pip install -r projects/document-hub/requirements.txt
.venv/bin/python -m unittest discover -s projects/document-hub
```

لتشغيل مثال pgvector واختبارات PostgreSQL، اضبط `ACADEMY_PGVECTOR_DSN` إلى قاعدة مختبر منفصلة فيها امتداد vector. يعرض محقق الدروس أمثلة التكامل التي تحتاج إعداداً عند غياب الاتصال.

يولّد سكربت التأليف JSON وصفحات HTML مستقلة وأمثلة Python. ملفات النشر هي صفحات الجذر ومجلدات `assets` و`curriculum` و`data` و`datasets` و`examples` و`projects`. حافظ على المسارات النسبية عند النشر.

لاختبار الواجهة، ثبّت Playwright في بيئة التطوير، وشغّل الخادم على المنفذ 8127، ثم نفّذ `node scripts/browser-test.cjs`. يدعم السكربت متغير `ACADEMY_BROWSER` لمسار متصفح Chromium مثبت و`ACADEMY_URL` لعنوان الخادم.
