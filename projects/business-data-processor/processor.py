"""Summarize synthetic German invoice exports in integer cents."""
from argparse import ArgumentParser
import csv
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
from typing import TextIO


def summarize(source: TextIO) -> dict:
    reader = csv.DictReader(source, delimiter=";")
    if reader.fieldnames != ["invoice", "amount"]:
        raise ValueError("Expected invoice;amount header")
    total = 0
    accepted = set()
    rejected = []
    for line, row in enumerate(reader, 2):
        identifier = (row["invoice"] or "").strip()
        try:
            if not identifier or identifier in accepted:
                raise ValueError("Missing or repeated invoice ID")
            if None in row or not row["amount"]:
                raise ValueError("Expected one amount")
            cents = Decimal(row["amount"].replace(",", ".")) * 100
            if not cents.is_finite() or cents != cents.to_integral_value():
                raise ValueError("Amount must contain whole cents")
        except (ValueError, InvalidOperation) as error:
            reason = "Invalid decimal amount" if isinstance(error, InvalidOperation) else str(error)
            rejected.append({"line": line, "reason": reason})
        else:
            accepted.add(identifier)
            total += int(cents)
    return {"accepted": len(accepted), "total_cents": total, "rejected": rejected}


def main() -> None:
    parser = ArgumentParser()
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    try:
        with args.source.open(encoding="utf-8-sig", newline="") as source:
            result = summarize(source)
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
