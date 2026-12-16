# Applied AI Engineering Academy

خارطة طريق عربية (RTL) لمهندس الذكاء الاصطناعي من الصفر إلى الاحتراف: 8 مستويات أساسية في 15 مرحلة، ومعها مسار تطبيقي من مرحلتين لـ PHP و Laravel، في 198 درساً ومشاريع بلغات Python و PHP و Laravel. المنصة كلها ملف واحد هو `index.html`، يضم التصميم والكود والمنهج وملفات المختبر. راجع [المنهج](CURRICULUM.md) و[حالة المحتوى](CONTENT_STATUS.md).

## النشر على GitHub Pages

1. ادفع الفرع `main` إلى GitHub.
2. افتح Settings ثم Pages في المستودع.
3. اختر Deploy from a branch، ثم الفرع `main` والمجلد `/ (root)`، واحفظ.

بعد دقيقة تقريباً تظهر الأكاديمية على `https://<اسم-المستخدم>.github.io/<اسم-المستودع>/`.

- `index.html` مستقل بذاته. يعمل إذا نُشر وحده، ويعمل إذا فُتح من القرص مباشرة.
- الملف `.nojekyll` يجعل GitHub يخدم الملفات كما هي دون معالجة Jekyll.
- التنقل يعتمد على جزء الرابط بعد `#`، مثل `#/lesson/functions`، فلا تحتاج الصفحات الفرعية إلى إعداد على الخادم.
- الخطوط تُحمّل من Google Fonts. عند انقطاع الشبكة تستعمل الصفحة خطوط النظام.

## التشغيل محلياً

افتح `index.html` في المتصفح، أو شغّل خادماً من جذر المشروع:

```sh
python3 -m http.server 8000
```

البحث متاح بزر البحث أو Control+K وCommand+K. يحفظ كل متصفح تقدم الدراسة محلياً، وتجد التصدير والاستيراد في الإعدادات.

## البنية

| المسار | الدور |
| --- | --- |
| `index.html` | الملف المنشور. يولّده سكربت البناء، فلا تحرّره يدوياً. |
| `src/template.html` و`src/app.css` و`src/app.js` | مصدر الواجهة: الهيكل والتصميم ومنطق التطبيق. |
| `content/roadmap.json` | المستويات والمراحل وترتيب الدروس. |
| `content/lessons/<المرحلة>/<الدرس>.txt` | نص الدرس: الشرح والكود والخرج والتمارين والاختبار. الصيغة موثقة في `content/AUTHORING.md`. |
| `content/projects.json` | المشاريع وخطواتها. |
| `scripts/` | `author.py` للتأليف و`build.py` للبناء و`validate.py` للتحقق. |
| `data/curriculum.json` و`examples/` | المنهج وملفات الأمثلة، يولّدهما `author.py` من `content/`. |
| `projects/` و`datasets/` | المشاريع والبيانات الاصطناعية. تُضمَّن الملفات المشار إليها داخل `index.html`. |

## التأليف والتحقق

بعد تعديل الواجهة في `src/` أعد البناء:

```sh
python3 scripts/build.py
```

بعد تعديل درس في `content/` افحص ملفه، ثم شغّل التأليف والتحقق الكامل:

```sh
python3 scripts/validate.py --lesson content/lessons/python/functions.txt
python3 scripts/lint.py content/lessons/python/functions.txt
python3 scripts/author.py
python3 scripts/validate.py
```

الأمر الأول يفحص بنية درس واحد ويشغّل مثاله في مجلد مؤقت، والثاني يفحص أسلوب النص العربي. `author.py` يكتب `examples/` و`data/curriculum.json` ويعيد بناء `index.html`. `validate.py` يتحقق من السجلات والمتطلبات السابقة وملفات المختبر، ومن أن `index.html` مطابق لآخر بناء، ثم يشغّل أمثلة الدروس كلها واختبارات كل مشروع. إذا أضفت إلى `content/roadmap.json` دروساً لم تُكتب بعد، أضف `--draft` إلى `author.py` و`validate.py`.

اختبارات أي مشروع تعمل وحدها بالأمر المذكور في صفحته، مثل:

```sh
python3 -m unittest discover -s projects/guarded-refund-agent
php projects/php-support-desk/tests.php
```

### ما تحتاجه الأمثلة

معظم الأمثلة تعمل بـ Python 3.9 أو أحدث دون أي حزمة. الأمثلة التي معها `requirements.txt` تحتاج Python 3.12 وحزمها. ثبّتها في بيئة افتراضية ثم مرّر مسار مفسرها إلى المحقق. يتطلب أول استعمال لـ tiktoken تنزيل بيانات الترميز العامة:

```sh
python3.12 -m venv .venv
for requirements in examples/*/requirements.txt; do
  .venv/bin/python -m pip install -r "$requirements" || exit 1
done
ACADEMY_EXAMPLE_PYTHON=.venv/bin/python python3 scripts/validate.py
.venv/bin/python -m pip install -r projects/document-hub/requirements.txt
.venv/bin/python -m unittest discover -s projects/document-hub
```

| المتغير | متى تحتاجه |
| --- | --- |
| `ACADEMY_EXAMPLE_PYTHON` | مسار مفسر Python 3.12 الذي ثُبّتت فيه حزم الأمثلة. |
| `ACADEMY_PGVECTOR_DSN` | قاعدة PostgreSQL منفصلة للمختبر فيها امتداد vector، لأمثلة PostgreSQL و pgvector. |
| `ACADEMY_LARAVEL_APP` | مسار تطبيق المختبر الذي تُشغَّل داخله دروس Laravel. |
| `ACADEMY_LIVE=1` | يشغّل أيضاً الطلب الحي في الدروس التي تدعمه، ويحتاج `LLM_BASE_URL` و`LLM_API_KEY` و`LLM_MODEL`. |

أمثلة PHP ومشروعها تحتاج PHP 8.2 أو أحدث في المسار. المحقق لا يفشل عند غياب أحد هذه المتطلبات: يتخطى الأمثلة والمشاريع التي تحتاجه ويذكرها بالاسم في آخر الخرج. مجموعة اختبارات المشروع التي تتخطى كل اختباراتها، لغياب PostgreSQL مثلاً، تُذكر كغير مُشغَّلة ولا تُحسب ناجحة.

### تطبيق مختبر Laravel

دروس Laravel ومشروعها ملفات تُنسخ إلى تطبيق Laravel حقيقي وتُشغَّل اختباراتها داخله. جهّز التطبيق مرة واحدة، ثم مرّر مساره في `ACADEMY_LARAVEL_APP`:

```sh
composer create-project laravel/laravel ai-lab
cd ai-lab
composer require laravel/ai
php artisan vendor:publish --provider="Laravel\Ai\AiServiceProvider"
composer require laravel/mcp
php artisan vendor:publish --tag=ai-routes
php artisan migrate
```

المحقق ينسخ ملفات كل درس إلى التطبيق بترتيب الخارطة ثم يشغّل اختباره، ويضبط `PAO_DISABLE=1` حتى يبقى ملخص الاختبارات نصاً مقروءاً. الدرس `laravel-ai-lab-setup` يشرح الخطوات نفسها للمتعلم.

لاختبار الواجهة آلياً، ثبّت Playwright في بيئة التطوير، وشغّل الخادم على المنفذ 8127، ثم نفّذ `node scripts/browser-test.cjs`. يدعم السكربت متغير `ACADEMY_BROWSER` لمسار متصفح Chromium مثبت و`ACADEMY_URL` لعنوان الخادم.
