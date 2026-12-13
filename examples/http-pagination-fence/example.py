def page(ids: list[int], after: int, through: int, size: int) -> list[int]:
    if not 0 <= after <= through or size < 1:
        raise ValueError("Invalid page bounds")
    return [identifier for identifier in sorted(ids) if after < identifier <= through][:size]

if __name__ == "__main__":
    ids = [1, 2, 3, 4]
    through = max(ids)
    first = page(ids, 0, through, 2)
    ids.append(5)
    second = page(ids, first[-1], through, 2)
    assert page(ids, second[-1], through, 2) == []
    print(first, second)
