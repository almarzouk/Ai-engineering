"""Extract and reconcile labeled EUR amounts from local invoice text."""
from argparse import ArgumentParser
from dataclasses import dataclass
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import unicodedata

LABELS = {
    "rechnungsnummer": "invoice_id",
    "رقم الفاتورة": "invoice_id",
    "nettobetrag": "net",
    "الصافي": "net",
    "umsatzsteuer": "tax",
    "الضريبة": "tax",
    "bruttobetrag": "gross",
    "الإجمالي": "gross",
}
AMOUNTS = ("net", "tax", "gross")
MAX_SOURCE_BYTES = 64 * 1024


@dataclass(frozen=True)
class Field:
    raw: str
    line: int


def find_fields(text: str) -> dict[str, Field]:
    fields = {}
    for number, row in enumerate(text.splitlines(), start=1):
        label, separator, raw = row.partition(":")
        label = unicodedata.normalize("NFKC", label).strip().casefold()
        key = LABELS.get(label)
        if not separator or key is None:
            continue
        if key in fields:
            raise ValueError(f"{key}: repeated at lines {fields[key].line} and {number}")
        fields[key] = Field(raw.strip(), number)
    required = ("invoice_id", *AMOUNTS)
    missing = [key for key in required if key not in fields]
    if missing:
        raise ValueError("Missing fields: " + ", ".join(missing))
    return fields


def parse_eur(field: Field) -> Decimal:
    text = "".join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in field.raw)
    match = re.fullmatch(r"([0-9]{1,12})(?:[,٫]([0-9]{2}))?\s+EUR", text)
    if not match:
        raise ValueError(f"line {field.line}: expected an ungrouped EUR amount")
    whole, fraction = match.groups()
    return Decimal(f"{whole}.{fraction or '00'}")


def extract_invoice(source: Path) -> dict:
    with source.open("rb") as stream:
        raw = stream.read(MAX_SOURCE_BYTES + 1)
    return extract_bytes(raw, source.name)


def extract_bytes(raw: bytes, filename: str) -> dict:
    if len(raw) > MAX_SOURCE_BYTES:
        raise ValueError("Invoice source exceeds the size limit")
    fields = find_fields(raw.decode("utf-8-sig"))
    invoice_id = fields["invoice_id"]
    if not invoice_id.raw or len(invoice_id.raw) > 80:
        raise ValueError(f"line {invoice_id.line}: invalid invoice identifier")
    amounts = {key: parse_eur(fields[key]) for key in AMOUNTS}
    if amounts["net"] + amounts["tax"] != amounts["gross"]:
        raise ValueError(f"line {fields['gross'].line}: gross does not equal net plus tax")
    normalized = {"invoice_id": invoice_id.raw}
    normalized.update({key: format(value, ".2f") for key, value in amounts.items()})
    return {
        "source": {"file": filename, "sha256": hashlib.sha256(raw).hexdigest()},
        "currency": "EUR",
        "fields": {
            key: {"value": value, "raw": fields[key].raw, "line": fields[key].line}
            for key, value in normalized.items()
        },
    }


def main():
    parser = ArgumentParser()
    parser.add_argument("source", type=Path)
    arguments = parser.parse_args()
    try:
        record = extract_invoice(arguments.source)
    except (OSError, ValueError) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(record, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
