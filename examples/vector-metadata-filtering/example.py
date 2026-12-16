import math
import random

TENANTS, TYPES, K = ("acme", "globex", "initech"), ("policy", "faq"), 5


def make_docs(count: int = 90) -> list:
    rng = random.Random(11)
    return [{"id": f"d{i:02}", "tenant": TENANTS[i % 3], "type": TYPES[rng.randrange(2)],
             "vector": [rng.gauss(0, 1) for _ in range(4)]} for i in range(count)]


def cosine(a: list, b: list) -> float:
    return sum(x * y for x, y in zip(a, b)) / (math.hypot(*a) * math.hypot(*b))


def ranked(docs: list, query: list) -> list:
    return sorted(docs, key=lambda d: (-cosine(d["vector"], query), d["id"]))


def matches(doc: dict, where: dict) -> bool:
    return all(doc[key] == value for key, value in where.items())


def post_filter(docs: list, query: list, where: dict, k: int) -> list:
    return [d for d in ranked(docs, query)[:k] if matches(d, where)]


def pre_filter(docs: list, query: list, where: dict, k: int) -> list:
    return ranked([d for d in docs if matches(d, where)], query)[:k]


def expanding(docs: list, query: list, where: dict, k: int) -> tuple:
    """Like an approximate index with iterative scans: widen the candidate list until k rows match."""
    fetch = k
    while True:
        found = [d for d in ranked(docs, query)[:fetch] if matches(d, where)][:k]
        if len(found) == k or fetch >= len(docs):
            return found, fetch
        fetch *= 2


if __name__ == "__main__":
    docs, query = make_docs(), [1.0, 0.5, -0.3, 0.2]
    where = {"tenant": "acme", "type": "policy"}
    print("unfiltered top-5 tenants:", [d["tenant"] for d in ranked(docs, query)[:K]])
    print("rows matching filter:", sum(matches(d, where) for d in docs), "of", len(docs))
    print("post-filter:", [d["id"] for d in post_filter(docs, query, where, K)])
    print("pre-filter: ", [d["id"] for d in pre_filter(docs, query, where, K)])
    found, fetch = expanding(docs, query, where, K)
    print("expanding:  ", [d["id"] for d in found], "after fetching", fetch)
    assert all(matches(d, where) for d in found)
