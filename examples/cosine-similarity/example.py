from math import hypot, isclose, isfinite

def cosine(left: tuple[float, ...], right: tuple[float, ...]) -> float:
    if len(left) != len(right):
        raise ValueError("Vector dimensions differ")
    left_length, right_length = hypot(*left), hypot(*right)
    if not all(isfinite(length) and length > 0 for length in (left_length, right_length)):
        raise ValueError("Vectors need finite, non-zero length")
    return sum((a / left_length) * (b / right_length) for a, b in zip(left, right))

if __name__ == "__main__":
    query = (1.0, 0.0)
    scores = [cosine(query, item) for item in ((7.0, 0.0), (0.0, 5.0), (-3.0, 0.0))]
    assert all(isclose(actual, expected) for actual, expected in zip(scores, (1, 0, -1)))
    print(*scores)
