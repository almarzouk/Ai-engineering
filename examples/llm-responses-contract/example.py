import json

def parse_result(raw: dict) -> dict:
    if raw.get("status") != "completed":
        raise ValueError("Response did not complete")
    texts = []
    for item in raw.get("output", []):
        if item.get("type") == "message" and item.get("role") == "assistant":
            for part in item.get("content", []):
                if part.get("type") == "refusal":
                    raise ValueError("Provider refused classification")
                if part.get("type") == "output_text":
                    texts.append(part["text"])
    if len(texts) != 1:
        raise ValueError("Expected one structured result")
    value = json.loads(texts[0])
    if not isinstance(value, dict):
        raise ValueError("Expected an object")
    return value

if __name__ == "__main__":
    raw = {"status": "completed", "output": [
        {"type": "reasoning"},
        {"type": "message", "role": "assistant", "content": [
            {"type": "output_text", "text": '{"category":"policy"}'},
        ]},
    ]}
    print(parse_result(raw)["category"])
