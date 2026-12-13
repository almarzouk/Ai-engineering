"""Input inspection for the first project milestone."""
import csv
from pathlib import Path
import sys

with Path(sys.argv[1]).open(encoding="utf-8-sig", newline="") as source:
    reader = csv.DictReader(source, delimiter=";")
    print(reader.fieldnames)
    print(next(reader, {}))
