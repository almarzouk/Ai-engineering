import csv
from decimal import Decimal
from io import StringIO

source = StringIO("invoice;amount\nA-7;12,50\n")
row = next(csv.DictReader(source, delimiter=";"))
amount = Decimal(row["amount"].replace(",", "."))
cents = amount * 100
if not cents.is_finite() or cents != cents.to_integral_value():
    raise ValueError("Expected whole cents")
print(int(cents))
