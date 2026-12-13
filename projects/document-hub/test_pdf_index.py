from pathlib import Path
import unittest

from pdf_index import chunks, page_manifest, route

SAMPLE = Path(__file__).resolve().parents[2] / "datasets" / "pdf" / "mixed-pages.pdf"


class PdfIndexTests(unittest.TestCase):
    def test_mixed_pdf_indexes_native_page_and_records_image_page(self):
        manifest = page_manifest(SAMPLE)
        self.assertEqual(manifest["pages"], [
            {"page": 1, "route": "native"},
            {"page": 2, "route": "ocr_candidate"},
        ])
        self.assertEqual(len(manifest["chunks"]), 1)
        item = manifest["chunks"][0]
        self.assertIn("Returns require a receipt", item["text"])
        self.assertEqual(item["page"], 1)
        self.assertEqual(item["id"], f"{manifest['source']['sha256']}:1:0")

    def test_empty_page_is_distinct_from_image_candidate(self):
        self.assertEqual(route(" ", has_images=False), "review")
        self.assertEqual(route(" ", has_images=True), "ocr_candidate")

    def test_overlap_preserves_coverage_without_redundant_end(self):
        pieces = list(chunks("1 2 3 4 5 6 7 8", size=6, overlap=2))
        self.assertEqual(pieces, [(0, 6, "1 2 3 4 5 6"), (4, 8, "5 6 7 8")])
