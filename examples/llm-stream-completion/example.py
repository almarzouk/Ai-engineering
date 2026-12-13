def collect(events):
    pieces = []
    for event in events:
        kind = event["type"]
        if kind == "response.output_text.delta":
            pieces.append(event["delta"])
        elif kind == "response.completed":
            return "completed", "".join(pieces)
        elif kind in {"response.failed", "response.incomplete", "error"}:
            break
    return "incomplete", "".join(pieces)

if __name__ == "__main__":
    delta = {"type": "response.output_text.delta", "delta": "Keep the receipt"}
    full = collect([delta, {"type": "response.completed"}])
    partial = collect([delta])
    assert full[1] == partial[1] and full[0] != partial[0]
    print(full[0], partial[0])
