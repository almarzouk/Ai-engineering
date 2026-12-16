import json
import os
import re
import sys
import urllib.error
import urllib.request

CHUNKS = {
    "R-1": "Refunds are available within 30 days of delivery.",
    "R-2": "Refunds are paid to the original payment method within 5 business days.",
    "S-1": "Standard shipping takes 3 to 5 business days inside the country.",
    "S-2": "International orders ship with tracking and take 7 to 14 business days.",
    "W-1": "Electronics carry a one year warranty against manufacturing defects.",
}
STOP = {"a", "an", "and", "are", "can", "do", "does", "for", "how", "i", "is", "it", "my", "the", "to", "until"}
HISTORY = [
    {"role": "user", "content": "When will I get my refund?"},
    {"role": "assistant", "content": "Refunds are paid to the original payment method."},
]
FOLLOW_UP = "And how long does it take?"
RECORDED = "How many business days until a refund is paid?"
MAX_CHARS = 200


def words(text: str) -> set:
    found = re.findall(r"[a-z0-9]+", text.casefold())
    return {w[:-1] if w.endswith("s") and len(w) > 3 else w for w in found} - STOP


def retrieve(query: str, k: int = 2) -> list:
    scored = [(len(words(query) & words(text)), cid) for cid, text in CHUNKS.items()]
    return [cid for score, cid in sorted(scored, key=lambda s: (-s[0], s[1])) if score > 0][:k]


def rewrite_messages(history: list, question: str) -> list:
    rules = "Rewrite the last question as one standalone search query. Reply with the query only."
    chat = "\n".join(f"{m['role']}: {m['content']}" for m in history)
    return [{"role": "system", "content": rules},
            {"role": "user", "content": f"{chat}\nuser: {question}"}]


def valid_rewrite(text: str, original: str) -> str:
    text = text.strip().strip("\"'")
    if text and "\n" not in text and len(text) <= MAX_CHARS:
        return text
    return original


def complete(messages: list) -> str:
    base, key, model = (os.environ.get(n) for n in ("LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL"))
    if not (base and key and model):
        sys.exit("set LLM_BASE_URL, LLM_API_KEY and LLM_MODEL to use --live")
    body = {"model": model, "messages": messages, "temperature": 0, "max_tokens": 60}
    headers = {"Authorization": "Bearer " + key, "Content-Type": "application/json"}
    try:
        request = urllib.request.Request(base.rstrip("/") + "/chat/completions", json.dumps(body).encode(), headers)
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.load(response)["choices"][0]["message"]["content"]
    except (urllib.error.URLError, KeyError) as error:
        sys.exit(f"model call failed: {error}")


if __name__ == "__main__":
    live = "--live" in sys.argv
    raw = complete(rewrite_messages(HISTORY, FOLLOW_UP)) if live else RECORDED
    used = valid_rewrite(raw, FOLLOW_UP)
    print("follow-up:", FOLLOW_UP, "->", retrieve(FOLLOW_UP))
    print("rewrite:  ", used, "->", retrieve(used))
    print("fallback: ", valid_rewrite("Sure!\nHere is a query:\nrefund time", FOLLOW_UP) == FOLLOW_UP)
