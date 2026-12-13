"""Build a page-level extraction manifest and indexable chunks from a local PDF."""
from argparse import ArgumentParser
import hashlib
from io import BytesIO
import json
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError

MAX_PDF_BYTES = 8 * 1024 * 1024
MAX_PDF_PAGES = 100


def route(text: str, *, has_images: bool) -> str:
    if sum(char.isalnum() for char in text) >= 12:
        return "native"
    return "ocr_candidate" if has_images else "review"


def chunks(text: str, *, size: int = 80, overlap: int = 12):
    if not 0 <= overlap < size:
        raise ValueError("Invalid chunk size or overlap")
    words = text.split()
    for start in range(0, len(words), size - overlap):
        end = min(start + size, len(words))
        yield start, end, " ".join(words[start:end])
        if end == len(words):
            break


def page_manifest(source: Path) -> dict:
    with source.open("rb") as stream:
        raw = stream.read(MAX_PDF_BYTES + 1)
    if len(raw) > MAX_PDF_BYTES:
        raise ValueError("PDF exceeds the input size limit")
    digest = hashlib.sha256(raw).hexdigest()
    reader = PdfReader(BytesIO(raw))
    if reader.is_encrypted:
        raise ValueError("Encrypted PDFs are outside this lab's input contract")
    if len(reader.pages) > MAX_PDF_PAGES:
        raise ValueError("PDF exceeds the page limit")
    pages = []
    indexed = []
    for number, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        decision = route(text, has_images=bool(len(page.images)))
        pages.append({"page": number, "route": decision})
        if decision == "native":
            indexed.extend({
                "id": f"{digest}:{number}:{start}",
                "page": number,
                "word_start": start,
                "word_end": end,
                "text": paragraph,
            } for start, end, paragraph in chunks(text))
    return {"source": {"file": source.name, "sha256": digest}, "pages": pages, "chunks": indexed}


def main():
    parser = ArgumentParser()
    parser.add_argument("source", type=Path)
    request = parser.parse_args()
    try:
        result = page_manifest(request.source)
    except (OSError, ValueError, PdfReadError) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
