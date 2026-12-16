import json
import re

CATEGORIES = {"delivery", "billing", "other"}
MESSAGE = "Order A-17 arrived two weeks late. I want to know why."
REPLIES = {  # scripted model: the first extract reply is cut off in the middle
    "extract": ['{"order_id": "A-17", "issue": "late deli',
                '{"order_id": "A-17", "issue": "late delivery"}'],
    "classify": ["delivery"],
    "draft": ["Hello, we are sorry that order A-17 arrived late. We are checking the delay now."],
}


class FakeModel:
    def __init__(self):
        self.calls = []

    def complete(self, step: str, prompt: str) -> str:
        self.calls.append((step, prompt))
        return REPLIES[step][sum(1 for name, _ in self.calls if name == step) - 1]


def gate_extract(text: str) -> dict:
    data = json.loads(text)
    if set(data) != {"order_id", "issue"} or not re.fullmatch(r"[A-Z]-\d+", str(data["order_id"])):
        raise ValueError("Expected exactly order_id and issue")
    return data


def gate_classify(text: str) -> str:
    if text not in CATEGORIES:
        raise ValueError("Unknown category " + repr(text))
    return text


def gate_draft(text: str) -> str:
    if not 20 <= len(text) <= 300:
        raise ValueError("Reply length out of range")
    return text


def run_step(model, step: str, prompt: str, gate, trace: list):
    for attempt in (1, 2):  # one bounded repair
        reply = model.complete(step, prompt)
        try:
            value = gate(reply)
        except ValueError as error:  # json.JSONDecodeError is a ValueError
            trace.append(f"{step} attempt {attempt}: rejected ({error.__class__.__name__})")
            prompt += f"\nYour last answer was rejected: {error}. Fix it."
            continue
        trace.append(f"{step} attempt {attempt}: ok")
        return value
    raise RuntimeError(f"Step {step} failed after repair")


def run_chain(model, message: str) -> tuple:
    trace = []
    facts = run_step(model, "extract", f"Return JSON with order_id and issue.\n{message}", gate_extract, trace)
    category = run_step(model, "classify", f"One word from {sorted(CATEGORIES)}: {facts['issue']}", gate_classify, trace)
    reply = run_step(model, "draft", f"Write a short {category} reply about {facts['order_id']}.", gate_draft, trace)
    return reply, trace


if __name__ == "__main__":
    model = FakeModel()
    reply, trace = run_chain(model, MESSAGE)
    print("\n".join(trace))
    print("model calls:", len(model.calls))
    print("reply:", reply)
