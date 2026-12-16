import json
import os
import re
import sys
import urllib.error
import urllib.request

STATUS = {"A-17": "shipped"}
TOOLS = [{"type": "function", "function": {
    "name": "order_status", "description": "Return the status of one order.",
    "parameters": {"type": "object", "properties": {"order_id": {"type": "string"}},
                   "required": ["order_id"], "additionalProperties": False}}}]
# Recorded replies in the Chat Completions shape: turn 1 asks for two tools, turn 2 answers.
RECORDED = [
    {"choices": [{"finish_reason": "tool_calls", "message": {"role": "assistant", "content": None, "tool_calls": [
        {"id": "call_1", "type": "function", "function": {"name": "order_status", "arguments": '{"order_id": "A-17"}'}},
        {"id": "call_2", "type": "function", "function": {"name": "refund_order", "arguments": "{}"}}]}}]},
    {"choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": "Order A-17 has shipped."}}]},
]


def post(messages: list) -> dict:
    body = {"model": os.environ.get("LLM_MODEL", "demo"), "messages": messages, "tools": TOOLS}
    request = urllib.request.Request(
        os.environ["LLM_BASE_URL"].rstrip("/") + "/chat/completions", data=json.dumps(body).encode("utf-8"),
        headers={"Authorization": "Bearer " + os.environ["LLM_API_KEY"], "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        sys.exit(f"HTTP {error.code}: {error.read().decode('utf-8').strip()[:200]}")


def execute(call: dict) -> str:
    function = call["function"]
    if function["name"] != "order_status":
        return json.dumps({"error": "unknown tool " + function["name"]})
    try:
        arguments = json.loads(function["arguments"])
        if set(arguments) != {"order_id"} or not re.fullmatch(r"[A-Z]-\d+", str(arguments["order_id"])):
            raise ValueError("order_id must look like A-17")
    except ValueError as error:  # includes JSON errors
        return json.dumps({"error": str(error)})
    return json.dumps({"status": STATUS.get(arguments["order_id"], "unknown")})


def run(send, question: str, budget: int = 4) -> str:
    messages = [{"role": "user", "content": question}]
    for step in range(1, budget + 1):
        choice = send(messages)["choices"][0]
        message = choice["message"]
        messages.append(message)
        print(f"step {step}: finish_reason={choice['finish_reason']}, roles={[m['role'] for m in messages]}")
        if choice["finish_reason"] != "tool_calls":
            return message["content"]
        for call in message["tool_calls"]:  # one tool message per call
            result = execute(call)
            print(f"  {call['id']} {call['function']['name']} -> {result}")
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": result})
    return "stopped: step budget reached"


if __name__ == "__main__":
    replies = iter(RECORDED)
    send = post if "--live" in sys.argv else (lambda messages: next(replies))
    print("answer:", run(send, "Where is order A-17?"))
