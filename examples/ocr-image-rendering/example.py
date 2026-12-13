from pathlib import Path
import pymupdf

if __name__ == "__main__":
    sample = Path(__file__).resolve().parents[2] / "datasets" / "invoice-processing" / "invoice-scan.pdf"
    with pymupdf.open(sample) as document:
        page = document[0]
        assert not page.get_text().strip()
        image = page.get_pixmap(dpi=150, alpha=False).tobytes("png")
        assert image.startswith(b"\x89PNG\r\n\x1a\n")
    print("page 1 rendered as PNG")
