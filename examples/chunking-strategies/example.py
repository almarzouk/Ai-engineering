import re

DOC = """# Returns
## Eligibility
Items can be returned within 30 days of delivery. Opened items are accepted only with the original packaging.
## Refunds
Refunds go to the original payment method. They arrive within 5 business days after we receive the item.
## Shipping
Standard shipping takes 3 to 5 business days. Express shipping takes 1 to 2 business days."""
CASES = [  # (question, sentence that holds the answer)
    ("Are opened items accepted?", "Opened items are accepted only with the original packaging."),
    ("When do refunds arrive?", "They arrive within 5 business days after we receive the item."),
    ("How long does express shipping take?", "Express shipping takes 1 to 2 business days."),
]


def sections(text: str) -> list:
    found, heading = [], ""
    for line in text.splitlines():
        if line.startswith("##"):
            heading = line.lstrip("# ").strip()
            found.append([heading, []])
        elif not line.startswith("#"):
            found[-1][1].append(line)
    return [(heading, " ".join(lines)) for heading, lines in found]


def fixed_chunks(text: str, size: int, overlap: int) -> list:
    words = text.split()
    step = size - overlap
    return [{"text": " ".join(words[i:i + size]), "section": "", "position": n}
            for n, i in enumerate(range(0, len(words), step))]


def structure_chunks(text: str, budget: int, source: str = "returns.md") -> list:
    chunks = []
    for heading, body in sections(text):
        sentences = re.findall(r"[^.]+\.", body)
        current = []
        for sentence in sentences:
            if current and len(" ".join(current + [sentence]).split()) > budget:
                chunks.append((heading, current))
                current = []
            current.append(sentence.strip())
        chunks.append((heading, current))
    return [{"text": f"{h}: " + " ".join(s), "section": h, "source": source, "position": n}
            for n, (h, s) in enumerate(chunks)]


def words(text: str) -> set:
    return {w.rstrip("s") for w in re.findall(r"[a-z0-9]+", text.lower())}


def evaluate(chunks: list) -> tuple:
    whole = top1 = 0
    for question, answer in CASES:
        whole += any(answer in c["text"] for c in chunks)
        best = max(chunks, key=lambda c: (len(words(question) & words(c["text"])), -c["position"]))
        top1 += answer in best["text"]
    return whole, top1


if __name__ == "__main__":
    structured = structure_chunks(DOC, 25)
    for name, chunks in [("fixed 14/0", fixed_chunks(DOC, 14, 0)), ("fixed 14/4", fixed_chunks(DOC, 14, 4)),
                         ("structure 25", structured)]:
        whole, top1 = evaluate(chunks)
        print(f"{name:13} chunks {len(chunks)} answer whole {whole}/{len(CASES)} top1 {top1}/{len(CASES)}")
    first = structured[0]
    print(first["source"], first["section"], first["position"], "|", first["text"])
