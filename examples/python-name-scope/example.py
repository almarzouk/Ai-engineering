from typing import Callable

def with_shipping(fee_cents: int) -> Callable[[int], int]:
    if fee_cents < 0:
        raise ValueError("Negative shipping fee")

    def add_shipping(subtotal_cents: int) -> int:
        return subtotal_cents + fee_cents

    return add_shipping

if __name__ == "__main__":
    local = with_shipping(0)
    regional = with_shipping(350)
    assert local(0) == 0 and regional(0) == 350
    print(local(1000), regional(1000))
