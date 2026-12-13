import json

def read_priority(raw: str) -> str:
    result = json.loads(raw)
    if isinstance(result, dict) and result.get("priority") in ("normal", "urgent"):
        return result["priority"]
    raise ValueError("Invalid priority")

print(read_priority('{"priority": "normal"}'))
