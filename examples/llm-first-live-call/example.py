import json
import os
import sys
import urllib.error
import urllib.request

# Recorded from a real call. It lets the lesson run offline and shows the response shape.
RECORDED = {
    "id": "chatcmpl-demo",
    "object": "chat.completion",
    "model": "demo-model",
    "choices": [
        {
            "index": 0,
            "message": {"role": "assistant", "content": "A token is a small piece of text that the model reads and writes."},
            "finish_reason": "stop",
        }
    ],
    "usage": {"prompt_tokens": 24, "completion_tokens": 15, "total_tokens": 39},
}


def build_request(question: str) -> dict:
    return {
        "model": os.environ.get("LLM_MODEL", "demo-model"),
        "messages": [
            {"role": "system", "content": "Answer in one short sentence."},
            {"role": "user", "content": question},
        ],
    }


def send(body: dict) -> dict:
    request = urllib.request.Request(
        os.environ["LLM_BASE_URL"].rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Authorization": "Bearer " + os.environ["LLM_API_KEY"], "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        sys.exit(f"HTTP {error.code}: {error.read().decode('utf-8')[:300]}")


def summarize(response: dict) -> str:
    choice = response["choices"][0]
    usage = response["usage"]
    return (
        f"answer: {choice['message']['content']}\n"
        f"finish_reason: {choice['finish_reason']}\n"
        f"tokens: {usage['prompt_tokens']} in + {usage['completion_tokens']} out"
    )


if __name__ == "__main__":
    body = build_request("What is a token?")
    response = send(body) if "--live" in sys.argv else RECORDED
    print(summarize(response))
