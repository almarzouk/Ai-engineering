import unicodedata

LABELS = {"bruttobetrag": "gross", "الإجمالي": "gross"}

def read_gross(text: str) -> dict:
    match = None
    for line, row in enumerate(text.splitlines(), start=1):
        label, separator, value = row.partition(":")
        normalized = unicodedata.normalize("NFKC", label).strip().casefold()
        if not separator or LABELS.get(normalized) != "gross":
            continue
        if match is not None:
            raise ValueError("Ambiguous gross amount")
        raw = value.strip()
        digits = "".join(str(unicodedata.decimal(char)) if char.isdecimal() else char for char in raw)
        match = {"raw": raw, "normalized": digits.replace("٫", ","), "line": line}
    if match is None:
        raise ValueError("Gross amount is missing")
    return match

if __name__ == "__main__":
    result = read_gross("فاتورة تجريبية\nالإجمالي: ١١٩٫٠٠")
    assert result == {"raw": "١١٩٫٠٠", "normalized": "119,00", "line": 2}
    assert read_gross("BRUTTOBETRAG: 119,00")["normalized"] == "119,00"
    print(result["normalized"])
