from inspect import signature

def quote(subtotal_cents: int, /, *, cost_cents: int = 0) -> int:
    if min(subtotal_cents, cost_cents) < 0:
        raise ValueError("Negative invoice amount")
    return subtotal_cents + cost_cents

if __name__ == "__main__":
    bound = signature(quote).bind(1000, cost_cents=125)
    try:
        signature(quote).bind(1000, 125)
    except TypeError:
        pass
    else:
        raise AssertionError("Unexpected positional parameter accepted")
    print(quote(*bound.args, **bound.kwargs))
