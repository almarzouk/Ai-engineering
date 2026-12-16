# Document Management REST API

مشروع مستقل يبني فهرس مستندات ومستخدمين على PostgreSQL وSQLAlchemy، ويقدّم نموذج صلاحيات قراءة وكتابة عبر FastAPI. يعمل المثال على عناوين وثائق اصطناعية.

## البدء

أنشئ قاعدة PostgreSQL مخصصة للمختبر وشغّل الأوامر من جذر الأكاديمية. عدّل عنوان الاتصال بما يلائم قاعدة محلية تملكها:

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r projects/document-management-api/requirements.txt
export DOCUMENTS_DSN='postgresql+psycopg://localhost/document_lab'
export DOCUMENTS_ADMIN_TOKEN="$(.venv/bin/python -c 'import secrets; print(secrets.token_urlsafe(32))')"
.venv/bin/python -m uvicorn app:create_app --factory --app-dir projects/document-management-api --no-access-log
```

ينشئ تشغيل المختبر جدولَي المستخدمين والمستندات في القاعدة المحددة. رمز المدير مُدخل وقت التشغيل، ويحفظ الخادم بصمته للتحقق. احتفظ بالرمز خلال دورات تشغيل المختبر التي تحتاج استمراره. إعادة التشغيل برمز جديد تدوّر اعتماد المدير الأولي.

## خطوات التنفيذ والقبول

1. شغّل `starter.py` باستخدام `uvicorn starter:app --app-dir projects/document-management-api` وجرّب `/documents/preview` للتحقق من عقد العنوان.
2. أنشئ مستودع PostgreSQL باعتماد جلسة لكل طلب. أنشئ مستخدم reader من `POST /users` باستخدام رمز المدير. يعرض الرد رمز المستخدم الجديد مرة واحدة. تحقق من أن reader يستطيع القراءة وتُرفض الكتابة بـ 403. يدعم المختبر كذلك editor.
3. نفّذ إنشاء المستند وقراءته وعرض القائمة، ثم تعديل النسخة وحذفها بشروط If-Match. بعد الإنشاء سجل Location وETag. اكتب تعديلين يستخدمان الوسم نفسه وتوقع نجاح واحد ورفض الآخر بـ 412.
4. استخدم مدخلات `datasets/document-management/fixtures.json`. اعرض أول صفحة بحجم 2، وأضف وثيقة جديدة، ثم أعد استعمال through وnext_after للصفحة التالية. يحد through من مجال المعرفات أثناء الجولة ولا يعزلها عن كل التحديثات المتزامنة.
5. افحص `/openapi.json` واعرض المعرفين listDocuments وupdateDocument. نفّذ اختبارات PostgreSQL:

```sh
.venv/bin/python -m unittest discover -s projects/document-management-api -v
```

تنشئ الاختبارات مخطط PostgreSQL مؤقتاً باسم عشوائي لكل حالة وتحذفه بعد إغلاق التطبيق. يحتاج حساب الاختبار صلاحية إنشاء مخطط في قاعدة المختبر. المشروع مثال محلي بصلاحيات قليلة ورموز عشوائية. يحتاج النشر الخارجي دورة حياة مستخدمين وربطاً بمزوّد هوية وترحيل مخطط مستقل.

## سجل التدقيق والترحيل المسبق

يحفظ إنشاء المستند أو تعديله أو حذفه حدث تدقيق في معاملة PostgreSQL نفسها. يعرض `GET /audit` للمدير معرف المنفذ والمستند والإجراء ورقم النسخة، دون محتوى الوثائق أو رموز المستخدمين. يثبت اختبار إخفاق قيد التدقيق أن العنوان والنسخة لا يتغيران عند فشل الحدث.

لتجربة ترحيل مخطط مستقل عن عمر التطبيق، استعمل قاعدة مختبر جديدة واضبط متغيرات الاتصال والرمز كما سبق:

```sh
.venv/bin/python projects/document-management-api/schema_admin.py --revision 0001_management_tables
.venv/bin/python projects/document-management-api/schema_admin.py
DOCUMENTS_REQUIRE_MIGRATIONS=1 .venv/bin/python -m uvicorn app:create_app --factory --app-dir projects/document-management-api --no-access-log
```

يطبق الأمر الأول مخطط الحسابات والمستندات. يضيف الثاني جدول التدقيق ويثبّت رقم المراجعة. في نمط الترحيل المسبق يتحقق العامل من رقم المراجعة ويوقف الإقلاع إذا لم يطابق النسخة المطلوبة. يُنشئ وضع المختبر الافتراضي الجداول الناقصة عند الإقلاع دون سجل Alembic؛ استخدم قاعدة مستقلة عند الانتقال إلى تجربة الترحيل، أو خطط لاعتماد مخطط موجود بعد مراجعة محتواه.
