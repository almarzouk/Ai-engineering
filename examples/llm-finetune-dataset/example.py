import hashlib
import json
from collections import Counter

LABELS = {"billing", "shipping", "returns", "other"}
SYSTEM = "Classify the support ticket. Reply with one label."
TICKETS = [
    ("I was charged twice for order 1182", "billing"), ("The invoice shows the wrong VAT number", "billing"),
    ("My card was declined but the money left my account", "billing"), ("My parcel has not arrived after ten days", "shipping"),
    ("Can you ship my order to a PO box?", "shipping"), ("The tracking page shows no updates", "shipping"),
    ("The shoes are too small, how do I send them back?", "returns"), ("I want to return a damaged kettle", "returns"),
    ("هل يمكنني إرجاع الحذاء بعد أسبوعين؟", "returns"), ("Do you have a store in Cairo?", "other"),
    ("Do you sell gift cards?", "other"), ("i was charged TWICE for order 1182 ", "billing"),
]
LINES = [json.dumps({"messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": text},
                                  {"role": "assistant", "content": label}]}, ensure_ascii=False) for text, label in TICKETS]
LINES += [
    '{"messages": [{"role": "user", "content": "Where is my refund?"}, {"role": "assistant", "content": "billing"}',
    '{"messages": [{"role": "user", "content": "Where is my refund?"}, {"role": "bot", "content": "billing"}]}',
    '{"messages": [{"role": "system", "content": "x"}, {"role": "user", "content": "Is the blue mug back in stock?"}]}',
    '{"messages": [{"role": "user", "content": "   "}, {"role": "assistant", "content": "other"}]}',
    '{"messages": [{"role": "user", "content": "Refund my order"}, {"role": "assistant", "content": "refund"}]}',
]


def problem(line: str):
    try:
        messages = json.loads(line)["messages"]
    except (json.JSONDecodeError, KeyError, TypeError):
        return "not a JSON object with messages"
    if any(m.get("role") not in ("system", "user", "assistant") for m in messages):
        return "unknown role"
    if not messages or messages[-1]["role"] != "assistant":
        return "last message is not from the assistant"
    if any(not str(m.get("content", "")).strip() for m in messages):
        return "empty content"
    if messages[-1]["content"] not in LABELS:
        return f"label {messages[-1]['content']!r} is not allowed"
    return None


def key(messages: list) -> str:
    user_text = " ".join(m["content"] for m in messages if m["role"] == "user")
    return " ".join(user_text.lower().split())


def split(examples: list, validation_percent: int = 30):
    train, validation = [], []
    for messages in examples:
        bucket = int(hashlib.sha256(key(messages).encode("utf-8")).hexdigest(), 16) % 100
        (validation if bucket < validation_percent else train).append(messages)
    return train, validation


if __name__ == "__main__":
    valid, seen = [], set()
    for number, line in enumerate(LINES, 1):
        reason = problem(line)
        messages = None if reason else json.loads(line)["messages"]
        if messages and key(messages) in seen:
            reason = "duplicate input"
        if reason:
            print(f"line {number}: {reason}")
            continue
        seen.add(key(messages))
        valid.append(messages)
    print("valid:", len(valid), "labels:", dict(sorted(Counter(m[-1]["content"] for m in valid).items())))
    train, validation = split(valid)
    assert not {key(m) for m in train} & {key(m) for m in validation}
    print("train:", len(train), "validation:", len(validation))
    print("validation inputs:", [m[1]["content"] for m in validation])
