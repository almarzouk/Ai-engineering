# AI Invoice Processing

مختبر مستقل لفاتورة EUR اصطناعية من صفحة واحدة. يقرأ مسار النص المضمّن رأس جدول البنود ويتحقق من مجموعها. إذا خلا الملف من النص المضمّن، يصيّر الصفحة ويجري OCR محلياً. يفحص المساران الحقول والإجمالي، ويعطي التقرير رقم الصفحة ومصدر الاستخراج.

```sh
python3.12 -m pip install -r projects/ai-invoice-processing/requirements.txt
python3.12 projects/ai-invoice-processing/invoice.py datasets/invoice-processing/invoice-table.pdf
python3.12 projects/ai-invoice-processing/invoice.py datasets/invoice-processing/invoice-scan.pdf
python3.12 -m unittest discover -s projects/ai-invoice-processing
```

الناتج المتوقع في العينتين إجمالي 50.00 EUR ومعرف F-100. المسار الرقمي يتضمن البند Service بقيمة 42.00. يقرأ مسار الصور حقول الرأس فقط. استخدم عينات المختبر للتجربة. يحتاج المستند الذي لا يوافق شكل الصفحة أو الحقول إلى مراجعة؛ دعم جداول الصور واللغات والعملات الأخرى عمل مستقل.
