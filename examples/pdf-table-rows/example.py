from pathlib import Path
import pdfplumber

if __name__ == "__main__":
    sample = Path(__file__).resolve().parents[2] / "datasets" / "invoice-processing" / "invoice-table.pdf"
    with pdfplumber.open(sample) as document:
        rows = document.pages[0].extract_table()
    assert rows[0] == ["Item", "Net EUR"]
    assert all(len(row) == 2 for row in rows)
    print(*rows[1])
