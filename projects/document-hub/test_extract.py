import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from extract import extract_invoice


SAMPLES = Path(__file__).resolve().parents[2] / "datasets" / "invoice-text"


class ExtractionTests(unittest.TestCase):
    def test_bilingual_fixtures_preserve_original_evidence(self):
        for name, value in [("invoice-de.txt", "119,00 EUR"), ("invoice-ar.txt", "١١٩٫٠٠ EUR")]:
            with self.subTest(name=name):
                path = SAMPLES / name
                result = extract_invoice(path)
                self.assertEqual(result["source"], {
                    "file": name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                })
                self.assertEqual(result["fields"]["gross"], {"line": 5, "raw": value, "value": "119.00"})

    def test_rejects_mismatched_total_with_line_number(self):
        self.assert_rejected(
            lambda text: text.replace("119,00", "118,99"), "line 5: gross",
        )

    def test_rejects_duplicate_label_across_languages(self):
        self.assert_rejected(
            lambda text: text + "الإجمالي: ١١٩٫٠٠ EUR\n", "gross: repeated at lines 5 and 6",
        )

    def test_rejects_other_currencies(self):
        self.assert_rejected(lambda text: text.replace("100,00 EUR", "100,00 USD"), "line 3: expected")

    def assert_rejected(self, change, reason):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "invoice.txt"
            path.write_text(change((SAMPLES / "invoice-de.txt").read_text(encoding="utf-8")), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, reason):
                extract_invoice(path)
