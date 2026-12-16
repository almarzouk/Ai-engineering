import re
from collections import Counter

PATTERN = re.compile(
    r"(?P<EMAIL>[\w.+-]+@[\w-]+\.[\w.-]*\w)"
    r"|(?P<CARD>(?<!\d)(?:\d[ -]?){12,18}\d(?!\d))"
    r"|(?P<PHONE>(?<!\d)\+?\d(?:[ -]?\d){7,13}(?!\d))"
)
MESSAGES = [
    "Hi, I'm Sara Haddad. Card 4111 1111 1111 1111 was charged twice. "
    "Call +44 20 7946 0958 or write to sara.h@example.com. Order ref 1234 5678 9012 3456.",
    "مرحباً، أنا ليلى من عمّان. رقمي ٠٧٩١٢٣٤٥٦٧ وبريدي layla@example.com",
]


def luhn_ok(number: str) -> bool:
    digits = [int(ch) for ch in number if ch.isdigit()][::-1]
    total = sum(d if i % 2 == 0 else (d * 2 - 9 if d > 4 else d * 2) for i, d in enumerate(digits))
    return total % 10 == 0


def redact(text: str, vault: dict):
    """Replace identifiers with typed placeholders. vault maps placeholder -> original."""
    counts = Counter()

    def replace(match):
        kind, value = match.lastgroup, match.group()
        if kind == "CARD" and not luhn_ok(value):
            return value  # long number that is not a card, e.g. an order reference
        for placeholder, original in vault.items():
            if original == value:
                return placeholder
        counts[kind] += 1
        number = sum(1 for key in vault if key.startswith(f"<{kind}_")) + 1
        placeholder = f"<{kind}_{number}>"
        vault[placeholder] = value
        return placeholder

    return PATTERN.sub(replace, text), counts


def fake_model(prompt: str) -> str:
    email = re.search(r"<EMAIL_\d+>", prompt).group()
    return f"Thanks, we have sent the details to {email}."


def restore(text: str, vault: dict) -> str:
    for placeholder, original in vault.items():
        text = text.replace(placeholder, original)
    return text


if __name__ == "__main__":
    for message in MESSAGES:
        vault = {}
        safe, counts = redact(message, vault)
        print("redacted:", safe)
        print("counts:  ", dict(sorted(counts.items())))
        print("restored:", restore(fake_model(safe), vault))
