from io import StringIO
import unittest

from processor import summarize


class ProcessorTest(unittest.TestCase):
    def test_summary_retains_valid_rows(self):
        rows = StringIO("invoice;amount\nA;12,50\nB;invalid\nC;-2,50\n")
        result = summarize(rows)
        self.assertEqual(result["accepted"], 2)
        self.assertEqual(result["total_cents"], 1000)
        self.assertEqual(result["rejected"][0]["line"], 3)

    def test_duplicate_and_subcent_amount_are_rejected(self):
        result = summarize(StringIO("invoice;amount\nA;2,50\nA;1,00\nB;0,005\n"))
        self.assertEqual(result["accepted"], 1)
        self.assertEqual(result["total_cents"], 250)
        self.assertEqual(len(result["rejected"]), 2)

    def test_unexpected_columns_fail_the_batch(self):
        with self.assertRaises(ValueError):
            summarize(StringIO("amount;invoice\n1,00;A\n"))
