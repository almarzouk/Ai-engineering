from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from hub import inventory


class InventoryTest(unittest.TestCase):
    def test_inventory_uses_stable_order_and_character_counts(self):
        with TemporaryDirectory() as temp:
            directory = Path(temp)
            (directory / "b.txt").write_text("ص", encoding="utf-8")
            (directory / "a.txt").write_text("office", encoding="utf-8")
            (directory / "ignore.csv").touch()
            result = inventory(directory)
            self.assertEqual([(row["name"], row["characters"]) for row in result], [
                ("a.txt", 6), ("b.txt", 1),
            ])
            self.assertEqual(len(result[0]["sha256"]), 64)

    def test_missing_directory_fails(self):
        with TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                inventory(Path(temp) / "missing")
