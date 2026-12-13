import tiktoken

def select_evidence(question: str, candidates: list[tuple[str, str]], budget: int) -> tuple[str, list[str]]:
    encode = tiktoken.get_encoding("o200k_base").encode_ordinary
    prompt = f"Question: {question}\nEvidence:\n"
    if len(encode(prompt)) > budget:
        raise ValueError("Question exceeds input budget")
    included = []
    for identifier, passage in candidates:
        candidate = f"{prompt}[{identifier}] {passage}\n"
        if len(encode(candidate)) <= budget:
            included.append(identifier)
            prompt = candidate
    return prompt, included

if __name__ == "__main__":
    candidates = [
        ("A", "Returns require a receipt."),
        ("B", " archived" * 200),
        ("C", "Items must be unopened."),
    ]
    prompt, chosen = select_evidence("How do I return an item?", candidates, 48)
    assert chosen == ["A", "C"]
    assert "[C] Items must be unopened." in prompt and "[B]" not in prompt
    assert select_evidence("Returns?", [], 48)[1] == []
    print(" ".join(chosen))
