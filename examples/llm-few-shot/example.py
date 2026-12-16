import json
import os
import re
import sys
import urllib.error
import urllib.request

ALLOWED = ("billing", "shipping", "returns", "other")
SYSTEM = "Classify the customer message. Reply with exactly one label: billing, shipping, returns or other."
POOL = [
    ("I was charged twice for order 1182", "billing"),
    ("The invoice shows the wrong VAT number", "billing"),
    ("My parcel has not arrived after ten days", "shipping"),
    ("Can you ship my order to a PO box?", "shipping"),
    ("The shoes are too small, how do I send them back?", "returns"),
    ("I want to return a damaged kettle", "returns"),
    ("هل يمكنني إرجاع الحذاء بعد أسبوعين؟", "returns"),
    ("Do you have a store in Cairo?", "other"),
]
RECORDED = {"choices": [{"message": {"role": "assistant", "content": "returns"}, "finish_reason": "stop"}]}


def words(text: str) -> set:
    return {word for word in re.findall(r"\w+", text.lower()) if len(word) > 3}


def select_examples(pool: list, text: str) -> list:
    """One example per label, the closest by word overlap; the closest of all goes last."""
    chosen = []
    for label in ALLOWED:
        candidates = [pair for pair in pool if pair[1] == label]
        chosen.append(max(candidates, key=lambda pair: len(words(pair[0]) & words(text))))
    return sorted(chosen, key=lambda pair: len(words(pair[0]) & words(text)))


def validate(examples: list, text: str) -> None:
    for example, label in examples:
        if label not in ALLOWED:
            raise ValueError(f"label {label!r} is not allowed")
        if words(example) == words(text):
            raise ValueError("the input is one of the examples")


def build_messages(examples: list, text: str) -> list:
    messages = [{"role": "system", "content": SYSTEM}]
    for example, label in examples:
        messages += [{"role": "user", "content": example}, {"role": "assistant", "content": label}]
    return messages + [{"role": "user", "content": text}]


def send(messages: list) -> dict:
    body = {"model": os.environ["LLM_MODEL"], "messages": messages}
    request = urllib.request.Request(
        os.environ["LLM_BASE_URL"].rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Authorization": "Bearer " + os.environ["LLM_API_KEY"], "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.load(response)
    except (urllib.error.URLError, TimeoutError) as error:
        sys.exit(f"request failed: {error}")


def read_label(reply: dict) -> str:
    label = reply["choices"][0]["message"]["content"].strip().lower().rstrip(".")
    return label if label in ALLOWED else "needs_review"


if __name__ == "__main__":
    text = "The kettle arrived broken, can I send it back for a refund?"
    examples = select_examples(POOL, text)
    validate(examples, text)
    messages = build_messages(examples, text)
    for example, label in examples:
        print(f"{label:<8} overlap={len(words(example) & words(text))}  {example}")
    print("roles:", " ".join(m["role"][0] for m in messages))
    print("example characters per request:", sum(len(m["content"]) for m in messages[1:-1]))
    reply = send(messages) if "--live" in sys.argv else RECORDED
    print("label:", read_label(reply))
