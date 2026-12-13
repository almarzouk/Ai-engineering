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

## 3. تصنيف مستند عبر مزوّد اصطناعي

بعد تثبيت تبعيات الخطوة الثانية شغّل:

```sh
.venv/bin/python projects/document-hub/classify.py datasets/documents/policy.txt
```

تتضمن النتيجة الفئة policy وحالة المراجعة false. استعمل نصاً عاماً لا يتضمن returns أو invoice لتحصل على unknown وتحتاج مراجعة. يتولى محلّل العقد رفض أي فئة أخرى. يستخدم المختبر ناقلاً محلياً يحاكي HTTP ولا يرسل الملف عبر الشبكة. حد 16 KiB حد محلي لحجم الملف يُفحص قبل التصنيف. عند استعمال مزوّد فعلي، حدد أيضاً ميزانية الرموز وفق عقده.

### تشغيل اختياري مع OpenAI Responses

اضبط `OPENAI_API_KEY` في بيئة التشغيل و`HUB_OPENAI_MODEL` إلى نموذج متاح في حسابك يدعم Structured Outputs. استعمل بيانات العينة الاصطناعية للتجربة:

```sh
.venv/bin/python projects/document-hub/classify.py datasets/documents/policy.txt --provider openai
```

يرسل هذا الوضع نص الملف إلى مزوّد خارجي. يطلب المحوّل `store: false` ومخطط تصنيف صارماً، ويفحص عدم اكتمال الرد والرفض قبل قبول الفئة. يبقى المزوّد الاصطناعي هو الخيار الافتراضي. غطت اختبارات التكامل الطلب والرد عبر ناقل محلي، والتشغيل الحي يحتاج إلى حساب ومفتاح.

## 4. استخراج حقول فاتورة نصية

شغّل المستخرج على نموذج اصطناعي:

```sh
python3 projects/document-hub/extract.py datasets/invoice-text/invoice-ar.txt
python3 -m unittest discover -s projects/document-hub -p test_extract.py
```

يعرض التقرير لكل حقل قيمته المطبعة ونصه الخام ورقم سطره، ويربطه باسم الملف وبصمته. جرّب النموذج الألماني في المجلد نفسه. يستوعب هذا المختبر حقولاً معرّفة بعلامة نقطتين، ومبالغ EUR دون فاصل آلاف. يفشل برمز خروج 2 عند تضارب التسميات أو عدم تطابق الإجمالي، ويعطي موضع الخطأ للمراجعة. مدخل المختبر هو النص المستخرج؛ مرحلة تحويل PDF أو الصور إلى نص تعمل قبله.

## 5. تجهيز صفحات PDF للفهرسة

بعد تثبيت التبعيات شغّل:

```sh
.venv/bin/python projects/document-hub/pdf_index.py datasets/pdf/mixed-pages.pdf
.venv/bin/python -m unittest discover -s projects/document-hub -p test_pdf_index.py
```

يضم ملف العينة صفحة تعليمات بنص رقمي وصفحة بصورة ممسوحة اصطناعية. يُقطّع نص الصفحة الأولى إلى مقتطفات مترابطة مع مواضعها، وتظهر الثانية كمرشح OCR في تقرير الصفحات. المعرف يضم بصمة المصدر ورقم الصفحة وموضع أول كلمة. يجهز المختبر المدخلات للاسترجاع؛ تشغيل OCR وإنتاج المتجهات خطوتان مستقلتان.

### البحث عن المقتطفات المحضّرة

```sh
.venv/bin/python projects/document-hub/search.py datasets/pdf/mixed-pages.pdf "returns receipt"
.venv/bin/python -m unittest discover -s projects/document-hub -p test_search.py
```

يعرض الطلب الصفحة الأولى ومعرّف المقتطف ودرجة التشابه. يحسب الخيار الافتراضي متجهات محلية من الكلمات بوصفها خط أساس لفظياً، ويطبق ترتيباً دقيقاً على مقتطفات العميل المحدد فقط. يحتفظ المختبر بفهرس الذاكرة طوال تشغيل الأمر.

لتجربة تضمين دلالي، شغّل Ollama محلياً وثبّت نموذج تضمين، ثم مرّر اسمه في `--ollama-model`. يحافظ المحوّل على نفس النموذج للفهرسة والاستعلام ويطلب رفض تجاوز نافذة النموذج. اختُبر عقده عبر HTTP اصطناعي، ونجح استرجاع الصفحة الأولى بسؤال معاد الصياغة على Ollama محلي باستخدام all-minilm. لتكرار التجربة استعمل `--ollama-model all-minilm` بعد تثبيت النموذج، وجرّب الاستعلام `"Can I send back my purchase?"`.

### التخزين الدائم والاسترجاع مع pgvector

ثبّت امتداد vector على خادم PostgreSQL محلياً، وأنشئ قاعدة مخصصة للمختبر. اضبط `ACADEMY_PGVECTOR_DSN` إلى اتصال بهذه القاعدة. يحتاج أمر الفهرسة إلى تفعيل الامتداد في القاعدة وحق إنشاء جدول المختبر. إذا تعذر تفعيله بحساب التطبيق، فعّله أولاً باستخدام حساب إدارة القاعدة.

```sh
.venv/bin/python projects/document-hub/vector_store.py office index datasets/pdf/mixed-pages.pdf
.venv/bin/python projects/document-hub/vector_store.py office query "returns receipt"
```

يخزّن هذا المختبر متجهات خط الأساس اللفظي بعرض 512، ويجري ترتيباً دقيقاً بعد حصر المرشحين بالعميل والنسخة. نطاق العميل في واجهة الأوامر مدخل مختبر يدوي. عند تعريض الفهرس لمستخدمين، تأتي هوية النطاق من خدمة مصادقة وتفويض. يبقى قياس الفهارس التقريبية وإدارة ترحيل مخطط النموذج الدائم عملاً منفصلاً.

## 6. اقتباس مدعوم أو امتناع

بعد الفهرسة شغّل:

```sh
.venv/bin/python projects/document-hub/answer.py office "returns receipt"
.venv/bin/python projects/document-hub/answer.py office "warranty"
.venv/bin/python -m unittest discover -s projects/document-hub -p test_vector_store.py
```

يعرض السؤال الأول مقتطف النص مع ملفه وصفحته. ينبغي أن يظهر للسؤال الثاني `insufficient_evidence`. هذه خطوة استخراجية من الفهرس، وتُقاس جودة الامتناع على مجموعة أكبر قبل استعمال حد المسافة في خدمة فعلية.

### البحث الهجين ومجموعة التقييم

```sh
.venv/bin/python projects/document-hub/hybrid.py office "returns receipt"
.venv/bin/python projects/document-hub/evaluate_search.py --k 2
```

يُرتّب المسار اللفظي عبر بحث PostgreSQL النصي، ويُرتّب المسار المتجهي عبر pgvector. يدمج المشروع الرتب بـ RRF ويعيد ترتيب نافذة صغيرة بمطابقة كلمات السؤال. تحسب مجموعة الأسئلة الاصطناعية Hit Rate وRecall لكلا المسارين وللدمج، باستخدام جدول جلسة مؤقت.

لتجربة اختيار اقتباس بمزوّد فعلي، اضبط أيضاً `HUB_OPENAI_MODEL` و`OPENAI_API_KEY` كما في خطوة التصنيف، واستخدم مستندات العينة:

```sh
.venv/bin/python projects/document-hub/generated_answer.py office "returns receipt"
```

يرسل الأمر السؤال ومقتطفاته إلى OpenAI Responses. يقبل التطبيق اقتباساً مطابقاً لأحد المقتطفات المعروضة أو امتناعاً صريحاً، ويقرأ الملف ورقم الصفحة من نتيجة الاسترجاع. اختُبر العقد عبر ناقل اصطناعي. التطابق الحرفي يفحص مصدر الاقتباس، ويظل تقييم مدى إجابته عن السؤال معياراً مستقلاً.

## 7. سير عمل قابل للاستئناف ومراجعة المشغّل

```sh
python3 projects/document-hub/workflow.py workflow.db office submit E-1 datasets/invoice-text/invoice-ar.txt
python3 projects/document-hub/workflow.py workflow.db office work
python3 projects/document-hub/workflow.py workflow.db office show E-1
```

يظهر السجل بالحالة `pending_review` بعد نجاح الاستخراج. افحص التفاصيل واستعمل رقم `revision` الذي عرضه الأمر الأخير. في قاعدة جديدة وبعد أول محاولة ناجحة يكون رقم النسخة 2:

```sh
python3 projects/document-hub/workflow.py workflow.db office review E-1 2 approved operator
python3 -m unittest discover -s projects/document-hub -p test_workflow.py
```

تحتفظ قاعدة المختبر بنسخة محدودة من النص حتى تعمل الإعادة على نفس البيانات. مفتاح الحدث ضمن النطاق يمنع إنشاء عمل مكرر. يعمل أمر `work` على مهمة واحدة، ويمكن استئناف المهمة بعد انتهاء الحجز. يؤجل العامل المهلة العابرة ويوقف الإعادة بعد ثلاث محاولات. يعيد قرار قديم رفضاً حتى يعيد المشغّل قراءة الحالة. اسم المشغّل يمرّ يدوياً في هذا المختبر المحلي؛ تستمد الواجهة الفعلية هوية المشغّل من جلسة مصادق عليها.

## 8. مساعد قراءة حالة المراجعة

بعد تسجيل حدث عبر خطوة سير العمل، شغّل:

```sh
.venv/bin/python projects/document-hub/review_agent.py workflow.db office status E-1
.venv/bin/python projects/document-hub/review_agent.py workflow.db office approve E-1
.venv/bin/python -m unittest discover -s projects/document-hub -p test_review_agent.py
```

في وضع القراءة يعرض المختبر معرف الحدث وحالته وحاجته إلى مراجعة. يتوقف طلب الموافقة عند `tool_denied` ويبقى اتخاذ القرار ضمن أمر المراجعة المعتمد. المخطط محلّي وحتمي كي يسهل اختبار القيود، وتبقى واجهة تمرير القرار من نموذج فعلي خطوة مستقلة. يوضح درس LangGraph بناء حالة المسار الشرطي باستعمال نفس حدود المثال.

## 9. خادم MCP محلي لحالة الفاتورة

تحتاج هذه الخطوة إلى Python 3.12. ثبّت تبعياتها في بيئة المختبر، ثم شغّل العميل على قاعدة أنشأتها الخطوة السابعة:

```sh
.venv/bin/python -m pip install -r projects/document-hub/requirements-mcp.txt
.venv/bin/python projects/document-hub/mcp_client.py workflow.db office E-1
.venv/bin/python -m unittest discover -s projects/document-hub -p test_mcp.py
```

ينشئ العميل عملية الخادم ويهيئ جلسة stdio قبل اكتشاف الأداة. يعرض الخادم `invoice_status` ومورد `invoice://events/{event_id}` ويقرأ ملف SQLite بوضع القراءة فقط. يتحكم المشغّل في نطاق العملية عند بدء التشغيل. يستطيع العميل إرسال معرف الحدث داخل طلب الأداة، وتبقى صلاحية اختيار نطاق التشغيل لدى مشغّل بيئة المختبر.

## 10. مجموعة مرجعية وبوابة تقييم للإجابة

استعمل قاعدة pgvector الخاصة بالمختبر:

```sh
.venv/bin/python projects/document-hub/evaluate_answers.py --split development
.venv/bin/python projects/document-hub/evaluate_answers.py --split holdout
.venv/bin/python -m unittest discover -s projects/document-hub -p test_answer_evaluation.py
```

يُشغّل التقرير مسار الإجابة الاستخراجي الفعلي. مجموعة التطوير ومجموعة التحقق تحتويان على ملفات مختلفة. تختبر البوابة الاقتباس ومعرفه وصفحته للأسئلة المدعومة، والامتناع للأسئلة بلا دليل، وتعرض العدد والنجاح لكل فئة. تُحمّل عينات القياس في جدول جلسة مؤقت، ولا تختلط مع فهرس المشروع الدائم.

لتجربة تراجع مقصود، شغّل التقرير مع `--split holdout --maximum-distance 0.01`. يجب أن يطبع JSON يظهر رفض فئة الإجابات المسندة ويخرج برمز 1. هذه المجموعة الاصطناعية الصغيرة تكشف الانحدارات المحددة؛ تُضاف عينات واقعية ومراجعة بشرية قبل اعتماد بوابة إنتاج.

## 11. جاهزية الخدمة والقياسات

```sh
HUB_READY_TIMEOUT=2 .venv/bin/python -m uvicorn api:create_app --factory --app-dir projects/document-hub --no-access-log
```

افحص `/health/live` و`/health/ready`. يُفتح SQLite بوضع القراءة فقط في فحص الجاهزية، ويتحقق من نسخة المخطط والجدول. عند فقد ملف القاعدة يرجع 503 بينما تستمر إشارة liveness. تُضبط مهلة انتظار قفل SQLite عبر `HUB_READY_TIMEOUT` من ثانية إلى خمس ثوان.

بعد تنفيذ طلبات تسجيل وقراءة، يعرض `/metrics` عد الطلبات ومجموع مددها بالثواني حسب اسم العملية وفئة الحالة. تساعد هذه القيم على استنتاج متوسط المدة، وهي مجمّعة داخل العملية الحالية فقط. يستبعد سجل التطبيق عنوان الوثيقة ومعرفها ومسار URL ومعاملات البحث. يعطّل الأمر سجل الوصول الافتراضي لـ Uvicorn لأنه قد يتضمن المسار. عند النشر الفعلي احصر نقاط الإدارة والقياس في نطاق تشغيل مناسب.

```sh
.venv/bin/python -m unittest discover -s projects/document-hub -p test_operations.py
```

## 12. واجهة متعددة العملاء وحصة طلبات مشتركة

أعد استعمال قاعدة المستندات أو اضبط `HUB_DATABASE` إلى ملف مختبر مستقل. أنشئ رمزاً عشوائياً للاختبار واحتفظ بتجزئته فقط في ملف العضويات المحلي:

```sh
export HUB_LAB_TOKEN="$(.venv/bin/python -c 'import secrets; print(secrets.token_urlsafe(32))')"
export HUB_MEMBERS_FILE=hub-members.local.json
.venv/bin/python - <<'PY'
import hashlib
import json
import os
from pathlib import Path

digest = hashlib.sha256(os.environ["HUB_LAB_TOKEN"].encode()).hexdigest()
membership = {"members": [{"subject": "local-operator", "token_sha256": digest,
                           "tenants": {"office": "editor", "warehouse": "reader"}}]}
Path(os.environ["HUB_MEMBERS_FILE"]).write_text(json.dumps(membership), encoding="utf-8")
PY
.venv/bin/python -m uvicorn enterprise_api:create_app --factory --app-dir projects/document-hub --no-access-log
```

أرسل الطلبات إلى `/tenants/office/documents` مع رأس `Authorization: Bearer` يحمل الرمز. جرّب إنشاء مستند في office ثم حاول الكتابة في warehouse، حيث لا يملك المستخدم إلا القراءة. تتحقق الخدمة من التفويض قبل حصة العميل، وتحافظ عمليات SQLite الذرية على العداد عند تعدد العمال على الملف نفسه. الحد الافتراضي 20 طلباً لكل نافذة ثابتة طولها دقيقة. عند الرفض، يوضح `Retry-After` موعد تجدد الحصة.

هذا مثال نشر محلي برموز ذات صلاحية ثابتة طوال إعداد المختبر. يحتاج النشر الخارجي ربط دورة الجلسات بمزوّد هوية وإدارة صلاحية الرموز والتدوير. لا تحفظ رمز المختبر في Git.

```sh
.venv/bin/python -m unittest discover -s projects/document-hub -p test_enterprise_api.py
```

### قراءة دفعة من حالات المستندات

مع تشغيل واجهة الخطوة الثانية، جرّب:

```sh
.venv/bin/python projects/document-hub/batch_status.py D-1 missing --concurrency 2 --request-timeout 2 --batch-timeout 10
.venv/bin/python -m unittest discover -s projects/document-hub -p test_batch_status.py
```

يشارك القارئ اتصال HTTPX بين القراءات، ويحد العمليات النشطة، ويعيد النتائج بترتيب المعرفات المدخلة. تفيد مهلة العملية في تصنيف طلب منفرد دون تعطيل بقية الدفعة، وتلغي المهلة الكلية الطلبات المتبقية عند انتهائها. تغطي الاختبارات مسارات واجهة المستندات الفعلية عبر ASGI وناقل HTTP اصطناعي لاختبار التأخير والإلغاء.
