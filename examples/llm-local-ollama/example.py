import json
import os
import sys
import urllib.error
import urllib.request

# Shaped like real replies from a local Ollama server, with placeholder model names.
RECORDED_MODELS = {
    "object": "list",
    "data": [
        {"id": "demo-small:1b", "object": "model", "created": 1700000000, "owned_by": "library"},
        {"id": "demo-large:8b", "object": "model", "created": 1700000000, "owned_by": "library"},
    ],
}
RECORDED_CHAT = {
    "object": "chat.completion",
    "model": "demo-small:1b",
    "choices": [{"index": 0, "message": {"role": "assistant", "content": "A refund policy explains when and how a customer gets money back."}, "finish_reason": "stop"}],
    "usage": {"prompt_tokens": 23, "completion_tokens": 14, "total_tokens": 37},
}


def call(path: str, body: dict = None) -> dict:
    """GET when body is None, POST otherwise. Only the base URL decides local or cloud."""
    request = urllib.request.Request(
        os.environ["LLM_BASE_URL"].rstrip("/") + path,
        data=json.dumps(body).encode("utf-8") if body is not None else None,
        headers={"Authorization": "Bearer " + os.environ["LLM_API_KEY"], "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        sys.exit(f"HTTP {error.code}: {error.read().decode('utf-8')[:300]}")
    except urllib.error.URLError as error:
        sys.exit(f"Cannot reach {os.environ['LLM_BASE_URL']}: {error.reason}. Is the server running?")


def pick_model(models: dict) -> str:
    names = [item["id"] for item in models["data"]]
    if not names:
        sys.exit("The server has no models. Pull one first.")
    return os.environ.get("LLM_MODEL") or names[0]


def build_request(model: str, question: str) -> dict:
    return {"model": model, "messages": [
        {"role": "system", "content": "Answer in one short sentence."},
        {"role": "user", "content": question},
    ]}


def summarize(models: dict, response: dict) -> str:
    choice, usage = response["choices"][0], response["usage"]
    return (
        f"models: {', '.join(item['id'] for item in models['data'])}\n"
        f"used: {response['model']}\n"
        f"answer: {choice['message']['content'].strip()}\n"
        f"finish_reason: {choice['finish_reason']}, tokens: {usage['prompt_tokens']} in + {usage['completion_tokens']} out"
    )


if __name__ == "__main__":
    live = "--live" in sys.argv
    models = call("/models") if live else RECORDED_MODELS
    body = build_request(pick_model(models), "What does a refund policy describe?")
    response = call("/chat/completions", body) if live else RECORDED_CHAT
    print(summarize(models, response))
