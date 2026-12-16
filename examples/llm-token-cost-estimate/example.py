from decimal import Decimal

def estimate(input_count: int, output_count: int) -> Decimal:
    if min(input_count, output_count) < 0:
        raise ValueError("Token counts must be nonnegative")
    return (input_count * Decimal("2") + output_count * Decimal("8")) / 1_000_000

if __name__ == "__main__":
    assert estimate(0, 0) == 0
    print(f"{estimate(1000, 500):.4f}")
