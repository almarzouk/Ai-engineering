import json
import re

SOURCE = "Invoice A-7 from Nile Supplies. 3 items. Total due: 125.50 USD by 2026-01-15."
NUMBER = re.compile(r"\d+(?:\.\d+)?")

# Five recorded replies to "Extract invoice and total as JSON", already normalized to text + stop reason.
RESPONSES = {
    "good": {"text": '{"invoice": "A-7", "total": 125.5}', "stop": "complete"},
    "cut_off": {"text": '{"invoice": "A-7", "tot', "stop": "truncated"},
    "blank": {"text": "  ", "stop": "complete"},
    "chatty": {"text": "Sure! The total is 125.50 USD.", "stop": "complete"},
    "invented": {"text": '{"invoice": "A-7", "total": 140.0}', "stop": "complete"},
}


def numbers_in(text: str) -> set:
    return {float(match) for match in NUMBER.findall(text)}


def inspect(response: dict, source_facts: str) -> list:
    """Return a list of problem labels. An empty list means the reply may be used."""
    text = response["text"].strip()
    if response["stop"] == "truncated":
        return ["truncated"]  # never parse or show a cut-off answer
    if not text:
        return ["empty"]
    labels = []
    try:
        data = json.loads(text)
        if not isinstance(data, dict) or set(data) != {"invoice", "total"}:
            labels.append("wrong_fields")
    except json.JSONDecodeError:
        labels.append("invalid_json")
    unsupported = numbers_in(text) - numbers_in(source_facts)
    if unsupported:
        labels.append("unsupported_number:" + ",".join(str(n) for n in sorted(unsupported)))
    return labels


if __name__ == "__main__":
    for name, response in RESPONSES.items():
        labels = inspect(response, SOURCE)
        print(f"{name:<9} {', '.join(labels) or 'ok'}")
