import hashlib
import json
import os
import sys
import urllib.error
import urllib.request

TEXTS = [
    "Refunds are issued within 14 days.",
    "Shipping is free above 50 dollars.",
    "Refunds are issued within 14 days.",
    "Reset your password from the account page.",
    "Invoices are emailed on the first of the month.",
]


def text_key(model: str, text: str) -> str:
    return hashlib.sha256(f"{model}\n{text}".encode("utf-8")).hexdigest()[:12]


def batches(items: list, size: int):
    for start in range(0, len(items), size):
        yield items[start:start + size]


def parse(response: dict, count: int) -> tuple:
    data = sorted(response["data"], key=lambda item: item["index"])
    if [item["index"] for item in data] != list(range(count)):
        raise ValueError("Missing or duplicate index in response")
    vectors = [item["embedding"] for item in data]
    if len({len(vector) for vector in vectors}) != 1:
        raise ValueError("Vectors in one response differ in dimension")
    return vectors, response["usage"]["prompt_tokens"]


def embed_all(texts: list, cache: dict, send, model: str, batch_size: int) -> tuple:
    missing = list(dict.fromkeys(t for t in texts if text_key(model, t) not in cache))
    calls = tokens = 0
    for batch in batches(missing, batch_size):
        vectors, used = parse(send({"model": model, "input": batch}), len(batch))
        for text, vector in zip(batch, vectors):
            cache[text_key(model, text)] = vector
        calls, tokens = calls + 1, tokens + used
    if len({len(vector) for vector in cache.values()}) > 1:
        raise ValueError("Cache mixes dimensions")
    return [cache[text_key(model, t)] for t in texts], calls, tokens


def simulated_send(body: dict) -> dict:
    data = []
    for index, text in enumerate(body["input"]):
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        data.append({"object": "embedding", "index": index, "embedding": [round(b / 255, 3) for b in digest[:4]]})
    data.reverse()  # real servers may not return items in input order
    words = sum(len(text.split()) for text in body["input"])
    return {"object": "list", "data": data, "model": body["model"], "usage": {"prompt_tokens": words, "total_tokens": words}}


def live_send(body: dict) -> dict:
    request = urllib.request.Request(
        os.environ["LLM_BASE_URL"].rstrip("/") + "/embeddings",
        data=json.dumps(body).encode("utf-8"),
        headers={"Authorization": "Bearer " + os.environ["LLM_API_KEY"], "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        sys.exit(f"HTTP {error.code}: {error.read().decode('utf-8')[:300]}")
    except urllib.error.URLError as error:
        sys.exit(f"Connection failed: {error.reason}")


if __name__ == "__main__":
    live = "--live" in sys.argv
    model = os.environ["LLM_EMBEDDING_MODEL"] if live else "demo-embedding"
    send = live_send if live else simulated_send
    cache = {text_key(model, TEXTS[1]): [0.1, 0.2, 0.3, 0.4]}  # already embedded earlier
    vectors, calls, tokens = embed_all(TEXTS, cache, send, model, batch_size=2)
    print(f"texts: {len(TEXTS)}, requests: {calls}, input tokens: {tokens}, dimension: {len(vectors[0])}")
    print("duplicate text shares one vector:", vectors[0] == vectors[2])
    print("order kept:", vectors[3] == parse(send({"model": model, "input": [TEXTS[3]]}), 1)[0][0])
    _, calls, tokens = embed_all(TEXTS, cache, send, model, batch_size=2)
    print(f"second run: requests {calls}, input tokens {tokens}")
