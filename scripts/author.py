"""Publish authored chapter records and downloadable code as static data."""
import json
from build import ROOT, build

chapters = ROOT / 'scripts/chapters'
exercises = {
    fields[0]: fields[1:]
    for line in (chapters / 'exercises.txt').read_text().splitlines()
    if (fields := line.split('|'))
}
def read_depth(path):
    records = {}
    for line in path.read_text().splitlines():
        slug, mistake, comparison, first, second, third, *questions = line.split('|')
        if slug in records or len(questions) != 15:
            raise ValueError(f'Expected unique detail record with three questions: {slug}')
        quiz = []
        for offset in range(0, len(questions), 5):
            label, good, wrong_a, wrong_b, explanation = questions[offset:offset + 5]
            quiz.append({
                'label': label, 'good': good, 'wrong': [wrong_a, wrong_b],
                'explanation': explanation,
            })
        records[slug] = {
            'mistake': mistake, 'comparison': comparison,
            'solutions': [first, second, third], 'quiz': quiz,
        }
    return records


depth = read_depth(chapters / 'depth.txt')
stages = {}
lessons = []
projects = [{
    'id': 'document-hub', 'title': 'Intelligent Business Document Hub',
    'url': 'projects/document-hub.html',
    'description': 'مسار تراكمي من أداة سطر أوامر إلى تصميم منصة مستندات متعددة العملاء. اختبر كل خطوة ببيانات محلية اصطناعية.',
    'milestones': [],
    'implementation': 'projects/document-hub/hub.py',
    'tests': 'projects/document-hub/test_hub.py',
    'sample': 'datasets/documents/policy.txt',
    'command': 'python3 projects/document-hub/hub.py datasets/documents',
    'test_command': 'python3 -m unittest discover -s projects/document-hub',
    'milestone_label': 'تطبيق الخطوة الأولى',
}]
for block in (chapters / 'core.txt').read_text().strip().split('\n---\n'):
    header, concept, use, practice, run, *lines = block.splitlines()
    group, slug, name, title, objective, reference = header.split('|')
    command, output = run.split('|', 1)
    stage_id = f'{group}-{slug}' if group not in stages else stages[group]['id']
    url = f'curriculum/{stage_id}/{slug}.html'
    earlier = lessons[-1]['id'] if lessons else None
    if group not in stages:
        stages[group] = {
            'id': stage_id, 'title': name, 'url': f'curriculum/{stage_id}/index.html',
            'number': int(group), 'prerequisite': lessons[-1]['stage'] if lessons else None,
            'description': objective,
        }
        projects[0]['milestones'].append({'lesson': slug, 'task': objective})
    intro, middle, advanced, solution, question, answer = exercises[slug]
    code = '\n'.join(lines) + '\n'
    example = f'examples/{slug}/example.py'
    (ROOT / example).parent.mkdir(parents=True, exist_ok=True)
    (ROOT / example).write_text(code, encoding='utf-8')
    requirements = f'examples/{slug}/requirements.txt'
    companion_files = sorted(
        path.relative_to(ROOT / 'examples' / slug).as_posix()
        for path in (ROOT / 'examples' / slug).glob('*/*.py')
    )
    lessons.append({
        'id': slug, 'stage': stage_id, 'url': url, 'title': title,
        'objective': objective, 'concept': concept, 'use': use, 'practice': practice,
        'reference': reference, 'command': command, 'output': output, 'code': code,
        'example': example,
        **({'companion_files': [
            {'path': f'examples/{slug}/{file}', 'label': file} for file in companion_files
        ]} if companion_files else {}),
        **({'required_env': 'ACADEMY_PGVECTOR_DSN'} if slug in {'pgvector-scoped-search', 'postgres-constraint-mapping', 'pgvector-hnsw-plan'} else {}),
        **({'requirements': requirements} if (ROOT / requirements).is_file() else {}),
        'prerequisites': [earlier] if earlier else [],
        'exercises': [
            {'id': f'{slug}-{number}', 'prompt': prompt}
            for number, prompt in enumerate((intro, middle, advanced), 1)
        ],
        **depth.get(slug, {}),
        'solution': solution, 'question': question, 'answer': answer,
    })
hub_tasks = [
    'نفّذ CLI يفهرس ملفات UTF-8 ويحسب طول النص وبصمة المحتوى. تحقّق من تجاهل الملفات غير النصية.',
    'اعرض بيانات مستند عبر GET. اكتب حالة نجاح وحالة 404 باستدعاء TestClient.',
    'أضف واجهة للمزوّد وتحقق من سجل التصنيف باستخدام مخرجات اصطناعية قبل اتصال حقيقي.',
    'استخرج حقول الفاتورة مع هوية الملف والصف. سجّل رفض الحقول غير الصالحة للمراجعة.',
    'رتّب النتائج المرشحة لكل عميل. قارن مجموعة صغيرة مرتبة يدوياً بالنتائج الفعلية.',
    'أعد مقتطفاً له مرجع واضح. أضف مثالين لسؤال قابل للإجابة وآخر يفتقر إلى الدليل.',
    'ثبّت انتقالات المعالجة إلى حالة مراجعة. جرّب تكرار الحدث وصمّم اختباراً لقرارين متزامنين.',
    'عرّف أداة قراءة لحالة المستند. اختبر رفض الأداة غير المسجلة والمعرف خارج النطاق.',
    'صمّم Resource لسياسة وأداة للبحث. ربط الرسائل واختبار رفض الوصول جزء من قبول التكامل.',
    'أضف أسئلة بمراجع صحيحة واحسب Recall@K. قارن النتيجة بعد تغيير طريقة التقطيع.',
    'قِس زمن الاسترجاع والحالة دون تضمين نص السؤال. وثّق طريقة متابعة تغيير إصدار البحث.',
    'وسّع مفاتيح الفهرسة والتخزين المؤقت بهوية العميل. اختبر معرف مستند متطابقاً عبر عميلين.',
]
for milestone, task in zip(projects[0]['milestones'], hub_tasks):
    milestone['task'] = task
projects[0]['milestones'][1].update({
    'lesson': 'document-http-api',
    'task': 'شغّل واجهة التسجيل والقراءة محلياً. استعمل بصمة CLI لإضافة سجل، وجرّب القراءة بعد إعادة تشغيل التطبيق. تحقّق من الترحيل وتجربة تكرار المعرّف في نطاقين.',
    'files': [
        {'url': 'projects/document-hub/batch_status.py', 'label': 'قارئ حالات المستندات المتزامن'},
        {'url': 'projects/document-hub/test_batch_status.py', 'label': 'اختبارات التزامن والإلغاء'},
        {'url': 'projects/document-hub/api.py', 'label': 'تطبيق FastAPI'},
        {'url': 'projects/document-hub/requirements.txt', 'label': 'التبعيات'},
        {'url': 'projects/document-hub/test_api.py', 'label': 'اختبارات التخزين والعزل'},
        {'url': 'projects/document-hub/README.md', 'label': 'خطوات التشغيل'},
    ],
    'command': 'python3 -m pip install -r projects/document-hub/requirements.txt\n'
               'python3 -m uvicorn api:create_app --factory --app-dir projects/document-hub',
})
projects[0]['milestones'][2].update({
    'lesson': 'llm-responses-contract',
    'task': 'شغّل المصنّف مع المزوّد الاصطناعي ثم افحص اختبارات عقد Responses. جرّب فئة معلومة وأخرى تحتاج مراجعة، وراجع خيار التشغيل الحي في تعليمات الخطوة.',
    'files': [
        {'url': 'projects/document-hub/classify.py', 'label': 'المصنّف ومحوّل المزوّد'},
        {'url': 'projects/document-hub/test_classify.py', 'label': 'اختبارات المصنّف'},
        {'url': 'projects/document-hub/README.md', 'label': 'خطوات التشغيل'},
    ],
    'command': 'python3 projects/document-hub/classify.py datasets/documents/policy.txt',
})
projects[0]['milestones'][3].update({
    'lesson': 'multilingual-fields',
    'task': 'استخرج حقولاً من فاتورتين اصطناعيتين بالعربية والألمانية. قارن النص الخام والقيم المطبّعة وسطر المصدر. بدّل الإجمالي وتأكد من رفض السجل مع موضع المراجعة.',
    'files': [
        {'url': 'projects/document-hub/extract.py', 'label': 'مستخرج حقول الفاتورة'},
        {'url': 'projects/document-hub/test_extract.py', 'label': 'اختبارات الاستخراج'},
        {'url': 'datasets/invoice-text/invoice-de.txt', 'label': 'فاتورة ألمانية اصطناعية'},
        {'url': 'datasets/invoice-text/invoice-ar.txt', 'label': 'فاتورة عربية اصطناعية'},
        {'url': 'projects/document-hub/README.md', 'label': 'خطوات التشغيل'},
    ],
    'command': 'python3 projects/document-hub/extract.py datasets/invoice-text/invoice-ar.txt',
})
projects[0]['milestones'][4].update({
    'lesson': 'pgvector-scoped-search',
    'task': 'حضّر مقتطفات قابلة للفهرسة من ملف PDF مختلط. احتفظ برقم الصفحة وموضع المقتطف وبصمة المصدر، وسجّل صورة الصفحة الثانية كمرشّحة لـ OCR ثم رتّب المقتطفات بمحرك البحث المحلي. قارن خط الأساس اللفظي بخيار التضمين في Ollama، وافحص بقاء الاسترجاع ضمن نطاق العميل.',
    'files': [
        {'url': 'projects/document-hub/vector_store.py', 'label': 'مخزن pgvector الدائم'},
        {'url': 'projects/document-hub/test_vector_store.py', 'label': 'اختبارات PostgreSQL'},
        {'url': 'projects/document-hub/search.py', 'label': 'محرك البحث ومحولات التضمين'},
        {'url': 'projects/document-hub/test_search.py', 'label': 'اختبارات البحث والعزل'},
        {'url': 'projects/document-hub/pdf_index.py', 'label': 'تهيئة صفحات PDF للفهرسة'},
        {'url': 'projects/document-hub/test_pdf_index.py', 'label': 'اختبارات مسارات الصفحات'},
        {'url': 'datasets/pdf/mixed-pages.pdf', 'label': 'ملف PDF اصطناعي مختلط'},
        {'url': 'projects/document-hub/README.md', 'label': 'خطوات التشغيل'},
    ],
    'command': 'python3 projects/document-hub/pdf_index.py datasets/pdf/mixed-pages.pdf\n'
               'python3 projects/document-hub/search.py datasets/pdf/mixed-pages.pdf "returns receipt"',
})
projects[0]['milestones'][5].update({
    'lesson': 'rag-retrieval-evaluation',
    'task': 'اسأل مستودع PostgreSQL بعد فهرسة PDF. قارن اقتباساً يحمل مرجع صفحة بحالة الامتناع لسؤال لا يدعمه المستند.',
    'files': [
        {'url': 'projects/document-hub/hybrid.py', 'label': 'البحث الهجين وإعادة الترتيب'},
        {'url': 'projects/document-hub/evaluate_search.py', 'label': 'تقييم الاسترجاع'},
        {'url': 'datasets/retrieval/office.json', 'label': 'أسئلة ومرشحات مرجعية'},
        {'url': 'projects/document-hub/generated_answer.py', 'label': 'اختيار اقتباس بمزوّد نموذج'},
        {'url': 'projects/document-hub/test_hybrid.py', 'label': 'اختبارات الاسترجاع واختيار الاقتباس'},
        {'url': 'projects/document-hub/answer.py', 'label': 'مسار الإجابة الاستخراجية'},
        {'url': 'projects/document-hub/test_vector_store.py', 'label': 'اختبارات الإسناد والامتناع'},
        {'url': 'projects/document-hub/README.md', 'label': 'خطوات التشغيل'},
    ],
    'command': 'python3 projects/document-hub/answer.py office "returns receipt"\n'
               'python3 projects/document-hub/evaluate_search.py --k 2',
})
projects[0]['milestones'][6].update({
    'lesson': 'workflow-human-review',
    'task': 'سجّل حدث فاتورة مرتين وتأكد من وجود مهمة واحدة. شغّل العامل وافحص نسخة المراجعة، ثم جرّب قراراً صادراً عن شاشة قديمة. اختبر استئناف المهمة بعد انقضاء حجز العامل.',
    'files': [
        {'url': 'projects/document-hub/workflow.py', 'label': 'طابور المعالجة والمراجعة'},
        {'url': 'projects/document-hub/test_workflow.py', 'label': 'اختبارات الاستئناف ومنع التكرار'},
        {'url': 'projects/document-hub/README.md', 'label': 'خطوات التشغيل'},
    ],
    'command': 'python3 projects/document-hub/workflow.py workflow.db office submit E-1 datasets/invoice-text/invoice-ar.txt\n'
               'python3 projects/document-hub/workflow.py workflow.db office work\n'
               'python3 projects/document-hub/workflow.py workflow.db office show E-1',
})
projects[0]['milestones'][7].update({
    'lesson': 'langgraph-routing',
    'task': 'شغّل مساعد حالة المهام على حدث سبق استخراجه. أرسل طلب موافقة وتحقق من رفض الأداة وبقاء المهمة قابلة للمراجعة البشرية.',
    'files': [
        {'url': 'projects/document-hub/review_agent.py', 'label': 'مساعد القراءة المحدودة'},
        {'url': 'projects/document-hub/test_review_agent.py', 'label': 'اختبارات النطاق والأدوات'},
        {'url': 'projects/document-hub/README.md', 'label': 'خطوات التشغيل'},
    ],
    'command': 'python3 projects/document-hub/review_agent.py workflow.db office status E-1\n'
               'python3 projects/document-hub/review_agent.py workflow.db office approve E-1',
})
projects[0]['milestones'][8].update({
    'lesson': 'mcp-stdio-session',
    'task': 'شغّل عميل MCP على قاعدة سير العمل. افحص اكتشاف أداة الحالة وقراءة مورد الحدث، ثم كرر الطلب في نطاق عميل آخر وتحقق من عزل النتيجة.',
    'files': [
        {'url': 'projects/document-hub/mcp_server.py', 'label': 'خادم MCP المحلي'},
        {'url': 'projects/document-hub/mcp_client.py', 'label': 'عميل MCP عبر stdio'},
        {'url': 'projects/document-hub/test_mcp.py', 'label': 'اختبارات الجلسة وقراءة المورد'},
        {'url': 'projects/document-hub/requirements-mcp.txt', 'label': 'تبعيات MCP'},
        {'url': 'projects/document-hub/README.md', 'label': 'خطوات التشغيل'},
    ],
    'command': 'python3 projects/document-hub/mcp_client.py workflow.db office E-1',
})
projects[0]['milestones'][9].update({
    'lesson': 'eval-release-gates',
    'task': 'شغّل تقييم الإجابة على مجموعة التطوير ثم مجموعة التحقق. افحص الإسناد والامتناع كلّاً على حدة، ثم اخفض حد المسافة وتحقق من رفض الانحدار.',
    'files': [
        {'url': 'datasets/evaluation/grounded-answers.json', 'label': 'مجموعة التقييم المرجعية'},
        {'url': 'projects/document-hub/evaluate_answers.py', 'label': 'تقرير الإجابات وبوابة الإصدار'},
        {'url': 'projects/document-hub/test_answer_evaluation.py', 'label': 'اختبارات مجموعة التقييم'},
        {'url': 'projects/document-hub/README.md', 'label': 'خطوات التشغيل'},
    ],
    'command': 'python3 projects/document-hub/evaluate_answers.py --split holdout',
})
projects[0]['milestones'][10].update({
    'lesson': 'service-health-probes',
    'task': 'شغّل واجهة المستندات وافحص مساري الصحة. اجمع زمن الطلبات حسب اسم العملية وفئة الاستجابة، ثم اختبر غياب أسماء الوثائق والمعرفات من سجلات التشغيل.',
    'files': [
        {'url': 'projects/document-hub/operations.py', 'label': 'مسارات الصحة والقياسات'},
        {'url': 'projects/document-hub/test_operations.py', 'label': 'اختبارات الجاهزية وخصوصية السجل'},
        {'url': 'projects/document-hub/README.md', 'label': 'خطوات التشغيل'},
    ],
    'command': 'python3 -m uvicorn api:create_app --factory --app-dir projects/document-hub --no-access-log',
})
projects[0]['milestones'][11].update({
    'lesson': 'enterprise-fixed-window',
    'task': 'شغّل واجهة المستندات متعددة العملاء. اختبر القارئ والمحرر عبر شركتين، والتحقق من scope قبل الاستعلام، ومشاركة الحصة بين نسختين من التطبيق.',
    'files': [
        {'url': 'projects/document-hub/enterprise_api.py', 'label': 'واجهة المؤسسات متعددة العملاء'},
        {'url': 'projects/document-hub/test_enterprise_api.py', 'label': 'اختبارات التفويض والحصص'},
        {'url': 'projects/document-hub/README.md', 'label': 'إنشاء بيانات اعتماد مختبر وتشغيل الخدمة'},
    ],
    'command': 'python3 -m uvicorn enterprise_api:create_app --factory --app-dir projects/document-hub --no-access-log',
})
projects.append({
    'id': 'business-data-processor', 'title': 'Business Data Processor',
    'url': 'projects/business-data-processor.html',
    'description': 'تحتاج شركة خدمات إلى ملخص يومي لفواتير CSV مع سجل رفض يصلح للمراجعة. يقبل البرنامج ملف UTF-8 بفاصل منقوطة ويصدر تقرير JSON دون تعديل الملف المصدر.',
    'milestones': [
        {'lesson': 'python', 'task': 'شغّل الملف التمهيدي على بيانات العينة. افحص أسماء الأعمدة وأول صف. اجعل مسار الملف وسيطاً مطلوباً في CLI.'},
        {'lesson': 'invoice-csv', 'task': 'اعزل summarize لتقبل مجرى نصي. حوّل المبلغ إلى سنتات وأضف خطاً منفصلاً لكل صف مرفوض. احتفظ بالصف السابق عند تكرار المعرف.'},
        {'lesson': 'invoice-csv', 'task': 'شغّل الاختبارات ثم قارن تقرير العينة. معيار القبول فاتورتان و1000 سنت ورفضان عند السطرين 3 و5. تحقق من إنهاء الملف ذي الأعمدة الخطأ برمز 2.'},
    ],
    'starter': 'projects/business-data-processor/starter.py',
    'implementation': 'projects/business-data-processor/processor.py',
    'tests': 'projects/business-data-processor/test_processor.py',
    'sample': 'datasets/invoices.csv',
    'command': 'python3 projects/business-data-processor/processor.py datasets/invoices.csv',
    'test_command': 'python3 -m unittest discover -s projects/business-data-processor',
})
projects.append({
    'id': 'document-management-api', 'title': 'Document Management REST API',
    'url': 'projects/document-management-api.html',
    'description': 'مشروع FastAPI مستقل يدير المستندات والحسابات في PostgreSQL باستخدام SQLAlchemy، ويختبر الصلاحيات والتصفح وتحديث النسخ.',
    'milestones': [
        {'lesson': 'fastapi-dependency-overrides', 'task': 'ابدأ من مسار المعاينة. استخرج جلسة PostgreSQL إلى اعتماد يوفّر اتصال العمل لكل طلب.',
         'files': [
             {'url': 'projects/document-management-api/README.md', 'label': 'خطوات الإعداد والقبول'},
             {'url': 'projects/document-management-api/requirements.txt', 'label': 'تبعيات المشروع'},
         ],
         'command': 'python3 -m pip install -r projects/document-management-api/requirements.txt'},
        {'lesson': 'fastapi-openapi-contract', 'task': 'أضف حسابات محرر وقارئ واختبر منع الكتابة عند دور غير مناسب. تحقق من معرفات عمليات OpenAPI.'},
        {'lesson': 'http-pagination-fence', 'task': 'اقرأ صفحة وثائق بمعرف متابعة وسقف محدود. أضف سجلاً ثم أثبت أن الصفحة التالية ضمن الدورة القديمة تستبعده.'},
        {'lesson': 'http-conditional-update', 'task': 'استعمل ETag للتعديل والحذف، واختبر محاولة ثانية تستعمل إصداراً قديماً وتُرفض.'},
        {'lesson': 'alembic-expand-schema', 'task': 'رقِّ قاعدة الإصدار الأول إلى إصدار التدقيق. تحقق من بقاء المستندات، واختبر تراجع تحديث عند إخفاق كتابة حدث التدقيق.',
         'files': [
             {'url': 'projects/document-management-api/schema_admin.py', 'label': 'أمر الترحيل المسبق'},
             {'url': 'projects/document-management-api/migrations/versions/0001_management_tables.py', 'label': 'مراجعة المخطط الأولى'},
             {'url': 'projects/document-management-api/migrations/versions/0002_document_audit.py', 'label': 'مراجعة سجل التدقيق'},
         ],
         'command': 'python3 projects/document-management-api/schema_admin.py'},

    ],
    'starter': 'projects/document-management-api/starter.py',
    'implementation': 'projects/document-management-api/app.py',
    'tests': 'projects/document-management-api/test_app.py',
    'sample': 'datasets/document-management/fixtures.json',
    'command': 'python3 -m uvicorn app:create_app --factory --app-dir projects/document-management-api --no-access-log',
    'test_command': 'python3 -m unittest discover -s projects/document-management-api -v',
})
projects.append({
    'id': 'customer-support-assistant', 'title': 'AI Customer Support Assistant',
    'url': 'projects/customer-support-assistant.html',
    'description': 'مختبر FastAPI لدعم العملاء يقرأ حالة طلب اصطناعي بأداة مقيّدة، ويمتنع عند غياب الدليل. يدعم مخططاً محلياً وموصّلاً اختيارياً لواجهة Responses.',
    'milestones': [
        {'lesson': 'llm-tool-result-contract', 'task': 'تحقق من مدخل أداة قراءة حالة الطلب. جرّب معرفاً صالحاً ضمن حساب المختبر ثم معرفاً خارج النطاق.',
         'files': [
             {'url': 'projects/customer-support-assistant/README.md', 'label': 'خطوات تشغيل المختبر'},
             {'url': 'projects/customer-support-assistant/requirements.txt', 'label': 'تبعيات المشروع'},
         ],
         'command': 'python3 -m pip install -r projects/customer-support-assistant/requirements.txt'},
        {'lesson': 'llm-paired-variant-evaluation', 'task': 'حقن مخططاً يقترح أداة غير مسموحة وتأكد من الامتناع. قارن حالة نجاح الطلب بالحالة التي يتغير فيها نطاق الحساب.'},
        {'lesson': 'llm-stream-completion', 'task': 'شغّل بث حالة الرد وتحقق من الامتناع عن تثبيت الجزء المبتور عند انقطاع النموذج.',
         'files': [{'url': 'projects/customer-support-assistant/provider.py', 'label': 'موصّل Responses الاختياري'}],
         'command': 'python3 -m unittest discover -s projects/customer-support-assistant'},
    ],
    'implementation': 'projects/customer-support-assistant/app.py',
    'tests': 'projects/customer-support-assistant/test_app.py',
    'sample': 'datasets/customer-support/fixtures.json',
    'command': 'python3 -m uvicorn app:create_app --factory --app-dir projects/customer-support-assistant',
    'test_command': 'python3 -m unittest discover -s projects/customer-support-assistant',
})
projects.append({
    'id': 'ai-invoice-processing', 'title': 'AI Invoice Processing',
    'url': 'projects/ai-invoice-processing.html',
    'description': 'مشروع معالجة فاتورة PDF اصطناعية عبر جدول نصي أو مسار OCR محلي، مع مطابقة المبالغ وإحالة القيم المعيبة للمراجعة.',
    'milestones': [
        {'lesson': 'pdf-table-rows', 'task': 'استخرج جدول الفاتورة النصية وقارن مجموع البنود بالصافي.',
         'files': [
             {'url': 'projects/ai-invoice-processing/README.md', 'label': 'خطوات تشغيل المشروع'},
             {'url': 'projects/ai-invoice-processing/requirements.txt', 'label': 'تبعيات PDF وOCR'},
         ],
         'command': 'python3 -m pip install -r projects/ai-invoice-processing/requirements.txt'},
        {'lesson': 'ocr-image-rendering', 'task': 'صيّر صفحة المسح واستخرج الحقول عبر OCR. أثبت بقاء رقم الصفحة في التقرير.',
         'files': [{'url': 'datasets/invoice-processing/invoice-scan.pdf', 'label': 'فاتورة مصوّرة اصطناعية'}],
         'command': 'python3 projects/ai-invoice-processing/invoice.py datasets/invoice-processing/invoice-scan.pdf'},
        {'lesson': 'invoice-field-accuracy', 'task': 'قارن المخرجات بالمرجع F-100 والإجمالي 50.00، ثم جرّب حقلاً غائباً وإجمالياً غير متطابق.'},
    ],
    'implementation': 'projects/ai-invoice-processing/invoice.py',
    'tests': 'projects/ai-invoice-processing/test_invoice.py',
    'sample': 'datasets/invoice-processing/invoice-table.pdf',
    'command': 'python3 projects/ai-invoice-processing/invoice.py datasets/invoice-processing/invoice-table.pdf',
    'test_command': 'python3 -m unittest discover -s projects/ai-invoice-processing',
})
projects.append({
    'id': 'semantic-document-search', 'title': 'Semantic Document Search',
    'url': 'projects/semantic-document-search.html',
    'description': 'مشروع فهرسة واسترجاع PostgreSQL مع pgvector ومقارنة للدقيق وHNSW، وبحث هجين وخيار تضمين محلي.',
    'milestones': [
        {'lesson': 'pgvector-hnsw-plan', 'task': 'افهرس العينة ضمن نطاق محلي وافحص هل اختار PostgreSQL فهرس HNSW.',
         'files': [
             {'url': 'projects/semantic-document-search/README.md', 'label': 'خطوات تشغيل المشروع'},
             {'url': 'projects/semantic-document-search/requirements.txt', 'label': 'تبعيات المشروع'},
         ],
         'command': 'python3 -m pip install -r projects/semantic-document-search/requirements.txt'},
        {'lesson': 'ann-exact-recall', 'task': 'قارن Exact وANN بنفس النطاق والحد واقرأ جدول النتائج.'},
        {'lesson': 'ann-filtered-results', 'task': 'أعد الفهرسة لنطاق واحد واختبر بقاء النتائج في النطاقات الأخرى مستقلة، ثم جرّب البحث الهجين.'},
    ],
    'implementation': 'projects/semantic-document-search/search.py',
    'tests': 'projects/semantic-document-search/test_search.py',
    'sample': 'datasets/semantic-search/handbook.json',
    'command': 'python3 projects/semantic-document-search/search.py office index datasets/semantic-search/handbook.json',
    'test_command': 'python3 -m unittest discover -s projects/semantic-document-search',
})
(ROOT / 'data/curriculum.json').write_text(json.dumps({
    'stages': list(stages.values()), 'lessons': lessons, 'projects': projects,
}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
build()
