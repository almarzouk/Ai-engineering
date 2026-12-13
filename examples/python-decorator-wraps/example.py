from functools import wraps
from inspect import signature

def trace_calls(events):
    def decorate(function):
        @wraps(function)
        def wrapper(*args, **kwargs):
            try:
                return function(*args, **kwargs)
            finally:
                events.append(function.__name__)
        return wrapper
    return decorate

if __name__ == "__main__":
    calls = []

    @trace_calls(calls)
    def invoice_total(amount: int, *, quantity: int) -> int:
        if quantity < 1:
            raise ValueError("Invalid quantity")
        return amount * quantity

    total = invoice_total(50, quantity=3)
    try:
        invoice_total(50, quantity=0)
    except ValueError:
        pass
    else:
        raise AssertionError("Wrapped exception was lost")
    assert list(signature(invoice_total).parameters) == ["amount", "quantity"]
    print(invoice_total.__name__, total, len(calls))
