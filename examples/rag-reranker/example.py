import re

def tokens(text: str) -> set[str]:
    return set(re.findall(r"[^\W_]+", text.casefold()))

def rerank(query: str, candidates: list[tuple[str, str]], depth: int) -> list[str]:
    if depth < 1:
        raise ValueError("Candidate depth must be positive")
    words = tokens(query)
    scored = sorted(candidates[:depth], key=lambda candidate: -len(words & tokens(candidate[1])))
    return [identifier for identifier, _ in scored]

if __name__ == "__main__":
    candidates = [
        ("returns", "Ordinary returns require a receipt."),
        ("battery", "For battery returns, include the protective case."),
        ("warranty", "Warranty terms."),
    ]
    assert rerank("battery returns", candidates, 1) == ["returns"]
    print(" ".join(rerank("battery returns", candidates, 2)))
