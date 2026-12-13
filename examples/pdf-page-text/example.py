from pathlib import Path

from pypdf import PdfReader

def extract_pages(path: Path) -> list[tuple[int, str]]:
    reader = PdfReader(path)
    return [
        (number, (page.extract_text() or "").strip())
        for number, page in enumerate(reader.pages, start=1)
    ]

if __name__ == "__main__":
    sample = Path(__file__).resolve().parents[2] / "datasets" / "pdf" / "mixed-pages.pdf"
    pages = extract_pages(sample)
    assert len(pages) == 2 and "Returns" in pages[0][1]
    assert pages[1] == (2, "")
    print(", ".join(f"{number} {'text' if text else 'empty'}" for number, text in pages))
