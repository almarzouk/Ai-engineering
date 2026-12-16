import json

HISTORY = [
    {"role": "system", "content": "You are a support agent for a shop. Use tools for order facts."},
    {"role": "user", "content": "Where is order A-17 and when will it arrive please"},
    {"role": "assistant", "content": None, "tool_calls": [{"id": "c1", "function": {"name": "order_status", "arguments": '{"order_id": "A-17"}'}}]},
    {"role": "tool", "tool_call_id": "c1", "content": '{"status": "shipped", "eta": "Friday"}'},
    {"role": "assistant", "content": "Order A-17 shipped and should arrive on Friday."},
    {"role": "user", "content": "Can you also check order B-02 for me today"},
    {"role": "assistant", "content": None, "tool_calls": [{"id": "c2", "function": {"name": "order_status", "arguments": '{"order_id": "B-02"}'}}]},
    {"role": "tool", "tool_call_id": "c2", "content": '{"status": "pending", "eta": "unknown"}'},
    {"role": "assistant", "content": "Order B-02 is still pending."},
    {"role": "user", "content": "Thanks, and what was the status of A-17 again"},
]


def tokens(message: dict) -> int:  # rough estimate: one word is one token
    return len((message.get("content") or "").split()) + len(json.dumps(message.get("tool_calls", "")).split())


def total(messages: list) -> int:
    return sum(tokens(m) for m in messages)


def units(messages: list) -> list:
    """Group messages so a tool call and its results always stay together."""
    grouped = []
    for message in messages:
        if message["role"] == "tool":
            grouped[-1].append(message)
        else:
            grouped.append([message])
    return grouped


def fake_summary(dropped: list) -> str:  # a real system would ask a model here
    facts = [" ".join(m["content"].split()[:5]) for m in dropped if m["role"] == "user"]
    return "Summary of earlier turns (details may be missing): " + "; ".join(facts)


def trim(history: list, budget: int, archive: list) -> list:
    system, rest = history[0], units(history[1:])
    kept, used = [], total([system]) + 20  # 20 tokens are reserved for the summary
    for unit in reversed(rest):
        if kept and used + total(unit) > budget:  # the newest unit is always kept
            break
        kept.insert(0, unit)
        used += total(unit)
    dropped = [m for unit in rest[:len(rest) - len(kept)] for m in unit]
    archive.extend(dropped)  # the full text stays outside the context
    summary = [{"role": "system", "content": fake_summary(dropped)}] if dropped else []
    return [system, *summary, *[m for unit in kept for m in unit]]


if __name__ == "__main__":
    archive = []
    trimmed = trim(HISTORY, budget=75, archive=archive)
    print("before:", total(HISTORY), "tokens,", len(HISTORY), "messages")
    print("after:", total(trimmed), "tokens,", len(trimmed), "messages")
    print("roles:", [m["role"] for m in trimmed])
    print("summary:", trimmed[1]["content"])
    print("archived:", len(archive), "messages")
