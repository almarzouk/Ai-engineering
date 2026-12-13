def chunks_for_page(page: int, text: str, *, size: int = 6, overlap: int = 2):
    if page < 1 or not 0 <= overlap < size:
        raise ValueError("Invalid page or window")
    words = text.split()
    for start in range(0, len(words), size - overlap):
        end = min(start + size, len(words))
        yield {
            "page": page, "word_start": start, "word_end": end,
            "text": " ".join(words[start:end]),
        }
        if end == len(words):
            break

if __name__ == "__main__":
    chunks = list(chunks_for_page(2, "one two three four five six seven eight"))
    assert [item["word_end"] for item in chunks] == [6, 8]
    assert all(item["page"] == 2 for item in chunks)
    assert not list(chunks_for_page(3, ""))
    print(" ".join(f"{item['page']}:{item['word_start']}" for item in chunks))
