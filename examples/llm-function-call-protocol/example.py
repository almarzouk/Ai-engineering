import json

def continue_input(prior, output, statuses):
    calls = [item for item in output if item["type"] == "function_call"]
    identifiers = [item["call_id"] for item in calls]
    if len(set(identifiers)) != len(identifiers):
        raise ValueError("Duplicate call_id")
    results = []
    for item in calls:
        if item["name"] != "order_status":
            raise ValueError("Unsupported tool")
        order = json.loads(item["arguments"])["order_id"]
        results.append({
            "type": "function_call_output", "call_id": item["call_id"],
            "output": statuses.get(order, "unavailable"),
        })
    return [*prior, *output, *results]

if __name__ == "__main__":
    calls = [
        {"type": "function_call", "name": "order_status", "call_id": "call_1", "arguments": '{"order_id":"A"}'},
        {"type": "function_call", "name": "order_status", "call_id": "call_2", "arguments": '{"order_id":"B"}'},
    ]
    *_, first, second = continue_input([], calls, {"A": "ready", "B": "pending"})
    try:
        continue_input([], [calls[0], calls[0]], {})
    except ValueError:
        pass
    else:
        raise AssertionError("Duplicate call accepted")
    print(first["call_id"], first["output"], second["call_id"], second["output"])
