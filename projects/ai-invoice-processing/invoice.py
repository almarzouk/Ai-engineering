"""Extract and reconcile a single-page EUR invoice in the lab format."""
from argparse import ArgumentParser
from decimal import Decimal
from io import BytesIO
import json
from pathlib import Path
import re

import pdfplumber
import pymupdf

FIELDS = {
    "Invoice ID": "invoice_id", "Net EUR": "net", "Tax EUR": "tax", "Total EUR": "total",
}
LIMIT = 2 * 1024 * 1024
MONEY = re.compile(r"[0-9]{1,10}\.[0-9]{2}")


def parse_fields(lines: list[str]) -> dict:
    fields = {}
    for line in lines:
        label, separator, value = line.partition(":")
        if not separator or label.strip() not in FIELDS:
            continue
        key = FIELDS[label.strip()]
        if key in fields:
            raise ValueError(f"Duplicate invoice field: {key}")
        fields[key] = value.strip()
    if set(fields) != set(FIELDS.values()):
        raise ValueError("Missing invoice fields; review the source page")
    if not re.fullmatch(r"[A-Z0-9-]{1,40}", fields["invoice_id"]):
        raise ValueError("Invalid invoice identifier")
    if any(not MONEY.fullmatch(fields[key]) for key in ("net", "tax", "total")):
        raise ValueError("Expected ungrouped EUR amounts with two decimals")
    if Decimal(fields["net"]) + Decimal(fields["tax"]) != Decimal(fields["total"]):
        raise ValueError("Invoice total does not reconcile")
    return fields


def recognize(png: bytes) -> list[str]:
    from rapidocr_onnxruntime import RapidOCR

    engine = RapidOCR(intra_op_num_threads=2, inter_op_num_threads=1)
    rows, _ = engine(png)
    return [text.replace("：", ":") for _, text, score in (rows or []) if score >= 0.8]


def process(source: Path, *, ocr=recognize) -> dict:
    with source.open("rb") as stream:
        raw = stream.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError("Invoice PDF exceeds the input limit")
    with pymupdf.open(stream=raw, filetype="pdf") as document:
        if document.is_encrypted or len(document) != 1:
            raise ValueError("This lab expects one unencrypted invoice page")
        page = document[0]
        if max(page.rect.width, page.rect.height) > 1600:
            raise ValueError("Invoice page exceeds the raster size limit")
        text = page.get_text()
        if not text.strip():
            png = page.get_pixmap(dpi=150, alpha=False).tobytes("png")
            return {"page": 1, "source": "ocr", "fields": parse_fields(ocr(png))}

    fields = parse_fields(text.splitlines())
    with pdfplumber.open(BytesIO(raw)) as document:
        table = document.pages[0].extract_table()
    if not table or table[0] != ["Item", "Net EUR"] or len(table) < 2:
        raise ValueError("Missing or unsupported items table")
    items = []
    for row in table[1:]:
        if len(row) != 2 or not row[0] or not MONEY.fullmatch(row[1] or ""):
            raise ValueError("Invalid line item")
        items.append({"description": row[0], "net": row[1]})
    if sum(Decimal(item["net"]) for item in items) != Decimal(fields["net"]):
        raise ValueError("Item sum does not match invoice net")
    return {"page": 1, "source": "native", "fields": fields, "items": items}


def main():
    parser = ArgumentParser()
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    try:
        result = process(args.source)
    except (OSError, ValueError, RuntimeError) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
