import re
from collections import defaultdict

CHUNKS = {
    "R-1": "Refunds are available within 30 days of delivery.",
    "R-2": "Refunds are paid to the original payment method within 5 business days.",
    "R-3": "To return an item, pack it unused and print the return label from your account.",
    "S-1": "Standard shipping takes 3 to 5 business days inside the country.",
    "S-2": "International orders ship with tracking and take 7 to 14 business days.",
    "W-1": "Electronics carry a one year warranty against manufacturing defects.",
    "A-1": "Reset your password from the sign in page using your email address.",
    "A-2": "Delete your account from the privacy settings page.",
}
STOP = {"a", "an", "and", "are", "can", "do", "for", "get", "how", "i", "is", "my", "the", "to"}
QUESTION = "How do I send back an item and get my money?"
GOLD = {"R-2", "R-3"}
VARIANTS = [  # recorded model output: one rephrasing per line
    "return an item",
    "refund payment method",
]
CAP = 3


def words(text: str) -> set:
    found = re.findall(r"[a-z0-9]+", text.casefold())
    return {w[:-1] if w.endswith("s") and len(w) > 3 else w for w in found} - STOP


def retrieve(query: str, k: int = 3) -> list:
    scored = [(len(words(query) & words(text)), cid) for cid, text in CHUNKS.items()]
    return [cid for score, cid in sorted(scored, key=lambda s: (-s[0], s[1])) if score > 0][:k]


def fuse(rankings: list, constant: int = 60) -> list:
    scores = defaultdict(float)
    for ranking in rankings:
        for rank, cid in enumerate(dict.fromkeys(ranking), start=1):
            scores[cid] += 1 / (constant + rank)
    return sorted(scores, key=lambda cid: (-scores[cid], cid))


def multi_retrieve(question: str, variants: list) -> tuple:
    queries = list(dict.fromkeys([question] + variants))
    rankings = [retrieve(query) for query in queries]
    return rankings, fuse(rankings)[:CAP]


def recall(found: list) -> float:
    return len(GOLD & set(found)) / len(GOLD)


if __name__ == "__main__":
    rankings, fused = multi_retrieve(QUESTION, VARIANTS)
    for query, ranking in zip([QUESTION] + VARIANTS, rankings):
        print(f"{ranking} <- {query}")
    print("fused:", fused)
    print(f"recall single={recall(rankings[0]):.2f} fused={recall(fused):.2f} retrievals={len(rankings)}")
