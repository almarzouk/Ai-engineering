def similarity(left: tuple, right: tuple) -> float:
    if len(left) != len(right):
        raise ValueError("Vector dimensions differ")
    return sum(a * b for a, b in zip(left, right))

vectors = [
    ("D-1", "other", (1.0, 0.0)),
    ("D-2", "office", (0.8, 0.2)),
    ("D-3", "office", (0.3, 0.7)),
]
query = (1.0, 0.0)
ranked = sorted(
    (row for row in vectors if row[1] == "office"),
    key=lambda row: similarity(row[2], query),
    reverse=True,
)
print(ranked[0][0])
