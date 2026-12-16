from typing import Optional

def delivery_fee(zone: str, fees: dict[str, int]) -> Optional[int]:
    return fees.get(zone)

def checkout_fee(zone: str, fees: dict[str, int]) -> int:
    fee = delivery_fee(zone, fees)
    if fee is None:
        raise LookupError("Delivery zone unavailable")
    return fee

fees = {"local": 0, "regional": 350}
assert delivery_fee("missing", fees) is None
assert checkout_fee("regional", fees) == 350
print(checkout_fee("local", fees))
