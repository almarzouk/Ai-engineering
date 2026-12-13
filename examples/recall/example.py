def recall_at_k(ranked: list[str], relevant: set[str], k: int) -> float:
    if k < 1 or not relevant:
        raise ValueError("Positive k and relevant evidence required")
    return len(set(ranked[:k]) & relevant) / len(relevant)

print(recall_at_k(["P-1", "P-7", "P-5"], {"P-1", "P-5"}, 2))
