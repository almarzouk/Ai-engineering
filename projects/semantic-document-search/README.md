# Semantic Document Search

مشروع مستقل يستخدم PostgreSQL وpgvector لفهرسة مقتطفات اصطناعية. يدعم الترتيب الدقيق، وHNSW، والبحث النصي مع دمج الرتب وإعادة ترتيب النافذة بتغطية كلمات السؤال.

فعّل امتداد vector في قاعدة مختبر منفصلة، واضبط `ACADEMY_PGVECTOR_DSN` إلى اتصال بهذه القاعدة. ثم نفّذ:

```sh
python3.12 -m pip install -r projects/semantic-document-search/requirements.txt
python3.12 projects/semantic-document-search/search.py office index datasets/semantic-search/handbook.json
python3.12 projects/semantic-document-search/search.py office compare "returns receipt" --k 2
python3.12 projects/semantic-document-search/search.py office search "returns receipt"
python3.12 -m unittest discover -s projects/semantic-document-search
```

ينشئ المسار الافتراضي متجهات لفظية ثابتة كخط أساس. لتجربة دلالية فعلية، شغّل Ollama محلياً وثبّت all-minilm، ثم أضف `--ollama-model all-minilm` قبل `index` وقبل `compare` أو `search`. جرّب السؤال `Can I send back my purchase?`. تُحفظ بيانات كل عميل وإصدار تمثيل منفصلة، ويستبدل إعادة الإدخال فهرس نفس النطاق والإصدار في معاملة واحدة.

يُظهر compare نتائج المسارين وRecall مقابل الدقيق. يضبط المختبر تفضيل المخطط بحيث يمكن رؤية مسار HNSW مع عينة صغيرة، ويكشف بالحقل ann_uses_hnsw إن اختير المسار فعلاً. أزمنة العينة للشرح، ويحتاج قياس الأداء إلى عينات أوسع دون فرض مخطط الإنتاج. اسم العميل في CLI جزء من تجربة محلية، ويحتاج النشر إلى نطاق مشتق من هوية مخولة.
