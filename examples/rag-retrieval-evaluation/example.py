def evaluate(examples: list[tuple[set[str], list[str]]], k: int) -> tuple[float, float]:
    if k <= 0 or not examples or any(not relevant for relevant, _ in examples):
        raise ValueError("Reference evidence and positive K are required")
    counts = [
        len(relevant.intersection(ranked[:k])) / len(relevant)
        for relevant, ranked in examples
    ]
    return sum(value > 0 for value in counts) / len(counts), sum(counts) / len(counts)

if __name__ == "__main__":
    cases = [({"P-1", "P-2"}, ["P-1", "X", "P-2"]), ({"P-3"}, ["P-4", "P-5"])]
    hit, recall = evaluate(cases, 2)
    assert (hit, recall) == (0.5, 0.25)
    print(f"hit={hit:.2f} recall={recall:.2f}")
