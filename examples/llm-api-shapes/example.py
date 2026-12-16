SYSTEM, QUESTION = "Answer in one short sentence.", "When will my refund arrive?"

# Recorded replies, trimmed to the fields this lesson reads.
CHAT_REPLY = {"choices": [{"message": {"role": "assistant", "content": "Within 5 business days."}, "finish_reason": "stop"}],
              "usage": {"prompt_tokens": 22, "completion_tokens": 6}}
RESPONSES_REPLY = {"status": "completed", "output": [
    {"type": "reasoning", "summary": []},
    {"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": "Within 5 business days."}]},
], "usage": {"input_tokens": 22, "output_tokens": 30}}
MESSAGES_REPLY = {"stop_reason": "max_tokens", "content": [
    {"type": "thinking", "thinking": "The policy says..."},
    {"type": "text", "text": "Refunds usually arrive within"},
], "usage": {"input_tokens": 20, "output_tokens": 1024}}

STOP = {"stop": "complete", "end_turn": "complete", "completed": "complete",
        "length": "truncated", "max_tokens": "truncated", "max_output_tokens": "truncated",
        "tool_calls": "tool_call", "tool_use": "tool_call", "content_filter": "filtered", "refusal": "refused", "pause_turn": "paused"}


def chat_request(model: str) -> dict:
    return {"url": "/v1/chat/completions", "body": {"model": model, "messages": [
        {"role": "system", "content": SYSTEM}, {"role": "user", "content": QUESTION}]}}


def responses_request(model: str) -> dict:
    return {"url": "/v1/responses", "body": {"model": model, "instructions": SYSTEM, "input": QUESTION}}


def messages_request(model: str) -> dict:
    return {"url": "https://api.anthropic.com/v1/messages",
            "headers": {"x-api-key": "<from env>", "anthropic-version": "2026-10-21", "content-type": "application/json"},
            "body": {"model": model, "max_tokens": 1024, "system": SYSTEM, "messages": [{"role": "user", "content": QUESTION}]}}


def normalize(shape: str, reply: dict) -> dict:
    if shape == "chat":
        choice = reply["choices"][0]
        text, raw = choice["message"]["content"], choice["finish_reason"]
        tokens = (reply["usage"]["prompt_tokens"], reply["usage"]["completion_tokens"])
    elif shape == "responses":
        text = "".join(part["text"] for item in reply["output"] if item["type"] == "message"
                       for part in item["content"] if part["type"] == "output_text")
        raw = reply["status"]
        if raw == "incomplete":
            raw = reply.get("incomplete_details", {}).get("reason", raw)
        tokens = (reply["usage"]["input_tokens"], reply["usage"]["output_tokens"])
    else:
        text = "".join(block["text"] for block in reply["content"] if block["type"] == "text")
        raw = reply["stop_reason"]
        tokens = (reply["usage"]["input_tokens"], reply["usage"]["output_tokens"])
    return {"text": text, "tokens_in": tokens[0], "tokens_out": tokens[1], "stop": STOP.get(raw, "other:" + raw)}


if __name__ == "__main__":
    shapes = [("chat", chat_request, CHAT_REPLY), ("responses", responses_request, RESPONSES_REPLY),
              ("messages", messages_request, MESSAGES_REPLY)]
    for shape, build, reply in shapes:
        request = build("demo-model")
        print(f"{shape:<9} POST {request['url']}  body keys: {', '.join(request['body'])}")
    for shape, build, reply in shapes:
        print(f"{shape:<9} {normalize(shape, reply)}")
