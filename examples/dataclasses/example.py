from dataclasses import dataclass

@dataclass(frozen=True)
class InvoiceItem:
    quantity: int
    unit_cents: int

    def __post_init__(self) -> None:
        if self.quantity < 1 or self.unit_cents < 0:
            raise ValueError("Invalid invoice item")

    @property
    def total_cents(self) -> int:
        return self.quantity * self.unit_cents

if __name__ == "__main__":
    assert InvoiceItem(1, 0).total_cents == 0
    try:
        InvoiceItem(0, 100)
    except ValueError:
        pass
    else:
        raise AssertionError("Zero quantity accepted")
    print(InvoiceItem(3, 250).total_cents)
