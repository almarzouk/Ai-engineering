from decimal import Decimal

def grade(expected: dict[str, str], extracted: dict[str, str]) -> dict[str, str]:
    result = {}
    for key, value in expected.items():
        if key not in extracted:
            result[key] = "missing"
        else:
            result[key] = "matched" if Decimal(extracted[key]) == Decimal(value) else "wrong"
    return result

if __name__ == "__main__":
    fields = grade({"net": "42.00", "tax": "8.00", "total": "50.00"}, {"net": "42.0", "total": "58.00"})
    assert fields["net"] == "matched"
    print(*fields.values())
