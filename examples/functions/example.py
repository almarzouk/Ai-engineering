def net_cents(subtotal: int, *, discount: int = 0) -> int:
    if subtotal < 0 or not 0 <= discount <= subtotal:
        raise ValueError("Invalid invoice amounts")
    return subtotal - discount

assert net_cents(1000) == 1000
assert net_cents(1000, discount=1000) == 0
try:
    net_cents(100, discount=101)
except ValueError:
    pass
else:
    raise AssertionError("Oversized discount accepted")
print(net_cents(1000, discount=275))
