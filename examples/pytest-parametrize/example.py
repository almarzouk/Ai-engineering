from dataclasses import dataclass
import re
import subprocess
import sys

import pytest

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

@pytest.mark.parametrize(
    ("quantity", "unit_cents", "total"),
    [(1, 150, 150), (2, 0, 0), (3, 250, 750)],
    ids=["minimum", "free", "multiple"],
)
def test_invoice_total(quantity, unit_cents, total):
    assert InvoiceItem(quantity, unit_cents).total_cents == total

@pytest.mark.parametrize("quantity,unit_cents", [(0, 100), (1, -1)])
def test_invalid_item(quantity, unit_cents):
    with pytest.raises(ValueError, match="Invalid invoice item"):
        InvoiceItem(quantity, unit_cents)

if __name__ == "__main__":
    report = subprocess.check_output(
        [sys.executable, "-m", "pytest", "-q", __file__], text=True,
    )
    print(re.search(r"\d+ passed", report)[0])
