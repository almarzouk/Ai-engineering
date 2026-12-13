from decimal import Decimal
import re

def amount(text: str) -> Decimal:
    if re.fullmatch(r"[0-9]{1,12}(?:\.[0-9]{1,2})?", text) is None:
        raise ValueError("Invalid currency amount")
    return Decimal(text)

def verify_total(net: str, tax: str, gross: str) -> Decimal:
    expected = amount(net) + amount(tax)
    if expected != amount(gross):
        raise ValueError(f"Gross amount differs from expected {expected:.2f}")
    return expected

if __name__ == "__main__":
    expected = verify_total("100", "19.00", "119.00")
    assert verify_total("0.10", "0.20", "0.30") == Decimal("0.30")
    try:
        verify_total("12.50", "2.38", "14.78")
    except ValueError:
        pass
    else:
        raise AssertionError("Mismatched gross amount accepted")
    print(f"{expected:.2f}")
