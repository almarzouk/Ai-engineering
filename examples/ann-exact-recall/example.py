def recall(exact: list[str], approximate: list[str], k: int) -> float:
    if k <= 0 or not exact:
        raise ValueError("Reference results and positive K are required")
    reference = set(exact[:k])
    return len(reference.intersection(approximate[:k])) / len(reference)

if __name__ == "__main__":
    assert recall(["A", "B"], ["B", "A"], 3) == 1
    print(f"{recall(['A', 'B', 'C'], ['A', 'D', 'C'], 3):.2f}")
