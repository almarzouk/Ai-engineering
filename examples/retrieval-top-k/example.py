def measures(ranked: list[str], relevant: set[str], *, k: int) -> tuple[int, float]:
    if k <= 0 or not relevant:
        raise ValueError("Positive K and reference evidence are required")
    for position, identifier in enumerate(ranked[:k], start=1):
        if identifier in relevant:
            return 1, 1 / position
    return 0, 0.0

if __name__ == "__main__":
    relevant = {"policy-2"}
    first = measures(["policy-2"], relevant, k=2)
    second = measures(["policy-1", "policy-2"], relevant, k=2)
    missing = measures(["policy-1", "policy-2"], relevant, k=1)
    assert first == (1, 1.0) and second == (1, 0.5) and missing == (0, 0.0)
    print(f"{second[0]} {second[1]:.2f} {missing[0]} {missing[1]:.2f}")
