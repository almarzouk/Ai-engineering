from pathlib import Path
import unittest

from invoice import parse_fields, process

SAMPLES = Path(__file__).resolve().parents[2] / "datasets" / "invoice-processing"


class InvoiceTests(unittest.TestCase):
    def test_native_table_is_reconciled(self):
        result = process(SAMPLES / "invoice-table.pdf")
        self.assertEqual((result["source"], result["page"]), ("native", 1))
        self.assertEqual(result["items"], [{"description": "Service", "net": "42.00"}])
        self.assertEqual(result["fields"]["total"], "50.00")

    def test_image_page_is_rasterized_before_ocr(self):
        def supplied(png):
            self.assertTrue(png.startswith(b"\x89PNG"))
            return ["Invoice ID: F-100", "Net EUR: 42.00", "Tax EUR: 8.00", "Total EUR: 50.00"]

        result = process(SAMPLES / "invoice-scan.pdf", ocr=supplied)
        self.assertEqual(result["source"], "ocr")
        self.assertEqual(result["fields"]["invoice_id"], "F-100")
        self.assertNotIn("items", result)

    def test_missing_and_inconsistent_fields_require_review(self):
        fields = ["Invoice ID: F-100", "Net EUR: 42.00", "Tax EUR: 8.00"]
        with self.assertRaisesRegex(ValueError, "Missing"):
            parse_fields(fields)
        with self.assertRaisesRegex(ValueError, "reconcile"):
            parse_fields(fields + ["Total EUR: 60.00"])
