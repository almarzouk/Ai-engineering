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
    "A-1": "Reset your password from the sign in page using your email address.",
}
STOP = {"can", "i", "get", "a", "the", "to", "of", "do", "is", "my", "after", "how", "are", "with", "from", "and", "for", "an"}
ABSTAIN = "INSUFFICIENT_EVIDENCE"
RECORDED = "Refunds are available within 30 days of delivery. [R-1]"


def words(text: str) -> set:
    found = re.findall(r"[a-z0-9]+", text.casefold())
    return {w[:-1] if w.endswith("s") and len(w) > 3 else w for w in found} - STOP


def retrieve(question: str, k: int = 2) -> list:
    scored = [(len(words(question) & words(text)), cid) for cid, text in CHUNKS.items()]
    return [cid for score, cid in sorted(scored, key=lambda s: (-s[0], s[1])) if score > 0][:k]


def build_messages(question: str, ids: list) -> list:
    sources = "\n".join(f"[{cid}] {CHUNKS[cid]}" for cid in ids)
    rules = ("Answer only from the numbered sources. Cite every claim as [id]. "
             f"If the sources do not answer the question, reply exactly {ABSTAIN}.")
    return [{"role": "system", "content": rules},
            {"role": "user", "content": f"Sources:\n{sources}\n\nQuestion: {question}"}]


def check(answer: str, ids: list) -> str:
    text = answer.strip()
    if text == ABSTAIN:
        return "abstained"
    cited = re.findall(r"\[([A-Z]+-\d+)\]", text)
    return "answered" if cited and all(c in ids for c in cited) else "rejected"


def env(name: str) -> str:
    return os.environ.get(name) or sys.exit(f"set {name} to use --live")


def ask(messages: list) -> str:
    url = env("LLM_BASE_URL").rstrip("/") + "/chat/completions"
    body = {"model": env("LLM_MODEL"), "messages": messages, "temperature": 0}
    headers = {"Authorization": "Bearer " + env("LLM_API_KEY"), "Content-Type": "application/json"}
    try:
        request = urllib.request.Request(url, json.dumps(body).encode(), headers)
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.load(response)["choices"][0]["message"]["content"]
    except (urllib.error.URLError, KeyError) as error:
        sys.exit(f"model call failed: {error}")


if __name__ == "__main__":
    question = "Can I get a refund after delivery?"
    ids = retrieve(question)
    answer = ask(build_messages(question, ids)) if "--live" in sys.argv else RECORDED
    print("retrieved:", ", ".join(ids))
    print("answer:", answer.strip())
    print("check:", check(answer, ids))
    print("forged:", check("Refunds last 90 days. [R-9]", ids))
