# حالة المحتوى

المحتوى مكتمل: كل الدروس المخططة مكتوبة بالصيغة الحالية.

| المستوى | المرحلة | المخطط | المكتوب | بالصيغة الحالية |
| --- | --- | --- | --- | --- |
| المستوى 0 | AI Engineering Foundations | 10 | 10 | 10 |
| المستوى 1 | Python Engineering | 29 | 29 | 29 |
| المستوى 2 | FastAPI & Backend Engineering | 24 | 24 | 24 |
| المستوى 3 | LLM Engineering | 24 | 24 | 24 |
| المستوى 3 | Document Processing | 10 | 10 | 10 |
| المستوى 4 | Embeddings & Vector Databases | 11 | 11 | 11 |
| المستوى 4 | Retrieval-Augmented Generation | 12 | 12 | 12 |
| المستوى 5 | AI Workflows & Automation | 7 | 7 | 7 |
| المستوى 5 | AI Agents & LangGraph | 10 | 10 | 10 |
| المستوى 5 | MCP & External Integrations | 7 | 7 | 7 |
| المستوى 6 | AI Evaluation & Testing | 9 | 9 | 9 |
| المستوى 6 | Production AI & LLMOps | 11 | 11 | 11 |
| المستوى 6 | AI Security & Guardrails | 8 | 8 | 8 |
| المستوى 7 | Enterprise AI Engineering | 6 | 6 | 6 |
| المستوى 7 | AI System Design | 4 | 4 | 4 |
| مسار تطبيقي | PHP AI Fundamentals | 7 | 7 | 7 |
| مسار تطبيقي | Laravel AI Engineering | 9 | 9 | 9 |
| | المجموع | 198 | 198 | 198 |

## المشاريع

| المشروع | اللغة | الخطوات | أمر الاختبار |
| --- | --- | --- | --- |
| Intelligent Business Document Hub | Python | 12 | `python3 -m unittest discover -s projects/document-hub` |
| Business Data Processor | Python | 3 | `python3 -m unittest discover -s projects/business-data-processor` |
| Document Management REST API | Python | 5 | `python3 -m unittest discover -s projects/document-management-api -v` |
| AI Customer Support Assistant | Python | 3 | `python3 -m unittest discover -s projects/customer-support-assistant` |
| AI Invoice Processing | Python | 3 | `python3 -m unittest discover -s projects/ai-invoice-processing` |
| Semantic Document Search | Python | 4 | `python3 -m unittest discover -s projects/semantic-document-search` |
| Guarded Refund Agent | Python | 10 | `python3 -m unittest discover -s projects/guarded-refund-agent` |
| PHP AI Support Desk | PHP | 7 | `php projects/php-support-desk/tests.php` |
| Laravel Support Copilot | Laravel | 7 | `php artisan test --no-ansi tests/Feature/Ai/SupportCopilotTest.php` |

## التحقق

آخر فحص كامل في 2026-12-16: `python3 scripts/validate.py` شغّل 196 مثالاً من 198، و7 من 9 مجموعات اختبار للمشاريع، بنجاح. و`python3 scripts/lint.py` لم يجد ملاحظات في 198 ملفاً. لم يُشغَّل الدرسان `postgres-constraint-mapping` و`pgvector-scoped-search` لغياب PostgreSQL. وللسبب نفسه تخطّت اختبارات مشروعي Document Management REST API و Semantic Document Search نفسها كلها، وتخطّت 6 من 56 اختباراً في Document Hub. المسارات الحية جُرّبت على نموذج محلي صغير لا يدعم الأدوات ولا الصور ولا التضمين.
