def gate(counts: dict, minimums: dict) -> list[str]:
    rejected = []
    for name, threshold in minimums.items():
        passed, total = counts.get(name, (0, 0))
        if not 0 <= threshold <= 1 or not 0 <= passed <= total:
            raise ValueError("Invalid metric contract")
        if total == 0 or passed / total < threshold:
            rejected.append(name)
    return rejected

if __name__ == "__main__":
    counts = {"grounded": (9, 10), "abstention": (2, 4)}
    assert gate({}, {"grounded": 0.9}) == ["grounded"]
    assert not gate({"grounded": (9, 10)}, {"grounded": 0.9})
    print(" ".join(gate(counts, {"grounded": 0.9, "abstention": 0.75})))
