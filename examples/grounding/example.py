from __future__ import annotations

chunks = {"P-2": "Returns within 14 days"}

def answer(keyword: str) -> tuple[str, str | None]:
    for identifier, text in chunks.items():
        if keyword.casefold() in text.casefold():
            return text, identifier
    return "Insufficient evidence", None

assert answer("warranty")[1] is None
print(answer("returns"))
