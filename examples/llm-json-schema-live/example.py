import json
import os
import sys
import urllib.error
import urllib.request

SCHEMA = {
    "type": "object",
    "properties": {
        "invoice_id": {"type": "string"}, "currency": {"type": "string", "enum": ["SAR", "USD", "EUR"]},
        "total": {"type": "number"}, "due_date": {"type": ["string", "null"]},
    },
    "required": ["invoice_id", "currency", "total", "due_date"],
    "additionalProperties": False,
}
TYPES = {"string": str, "number": (int, float), "null": type(None)}
DOCUMENT = "Invoice INV-2041 from Noor Supplies. Total due: 1150.00 SAR. Payment due by 2026-01-31."


def build_request(document: str) -> dict:
    system = {"role": "system", "content": "Extract the invoice fields. Use null when a field is missing."}
    return {
        "model": os.environ.get("LLM_MODEL", "demo-model"),
        "messages": [system, {"role": "user", "content": document}],
        "response_format": {"type": "json_schema", "json_schema": {"name": "invoice_fields", "strict": True, "schema": SCHEMA}},
    }


def schema_errors(data, schema: dict) -> list:
    if not isinstance(data, dict) or set(data) != set(schema["required"]):
        return ["keys do not match the schema"]
    errors = []
    for key, rule in schema["properties"].items():
        kinds = rule["type"] if isinstance(rule["type"], list) else [rule["type"]]
        value = data[key]
        if isinstance(value, bool) or not isinstance(value, tuple(TYPES[kind] for kind in kinds)):
            errors.append(f"{key} has the wrong type")
        elif "enum" in rule and value not in rule["enum"]:
            errors.append(f"{key} is not one of {rule['enum']}")
    return errors


def parse(response: dict, document: str) -> dict:
    choice = response["choices"][0]
    if choice["message"].get("refusal"):
        raise ValueError(f"refusal: {choice['message']['refusal']}")
    if choice["finish_reason"] == "length":
        raise ValueError("truncated output (finish_reason=length)")
    data = json.loads(choice["message"]["content"])
    errors = schema_errors(data, SCHEMA)
    if not errors and data["invoice_id"] not in document:
        errors.append(f"invoice_id {data['invoice_id']} is not in the document")
    if errors:
        raise ValueError("; ".join(errors))
    return data


def reply(content=None, refusal=None, finish_reason="stop") -> dict:
    return {"choices": [{"message": {"role": "assistant", "content": content, "refusal": refusal}, "finish_reason": finish_reason}]}


# Recorded responses in the Chat Completions shape: success, refusal, truncation, a well-formed invention.
RECORDED = {
    "ok": reply('{"invoice_id": "INV-2041", "currency": "SAR", "total": 1150.0, "due_date": "2026-01-31"}'),
    "refused": reply(refusal="I can't help with that request."),
    "truncated": reply('{"invoice_id": "INV-2041", "curr', finish_reason="length"),
    "invented": reply('{"invoice_id": "INV-9999", "currency": "SAR", "total": 1150.0, "due_date": null}'),
}


def send(body: dict) -> dict:
    url = os.environ["LLM_BASE_URL"].rstrip("/") + "/chat/completions"
    headers = {"Authorization": "Bearer " + os.environ["LLM_API_KEY"], "Content-Type": "application/json"}
    try:
        with urllib.request.urlopen(urllib.request.Request(url, json.dumps(body).encode(), headers), timeout=60) as response:
            return json.load(response)
    except (urllib.error.URLError, TimeoutError) as error:
        sys.exit(f"request failed: {error}")


if __name__ == "__main__":
    body = build_request(DOCUMENT)
    responses = {"live": send(body)} if "--live" in sys.argv else RECORDED
    for name, response in responses.items():
        try:
            print(f"{name}: accepted {parse(response, DOCUMENT)}")
        except ValueError as error:
            print(f"{name}: rejected, {error}")
