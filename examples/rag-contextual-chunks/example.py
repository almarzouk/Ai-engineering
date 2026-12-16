import re

# id: (section path, original text, recorded one-sentence context a model wrote at indexing time)
CHUNKS = {
    "RW-1": ("Refund Policy > Refund window", "It lasts 30 days from delivery.",
             "This chunk says how many days a customer has to ask for a refund."),
    "RP-1": ("Refund Policy > Payout", "Money returns to the original payment method in 5 business days.",
             "This chunk says how long a refund takes to reach the customer."),
    "SD-1": ("Shipping > Domestic delivery time", "It takes 3 to 5 business days.",
             "This chunk says how long standard shipping takes inside the country."),
    "WC-1": ("Warranty > Coverage length", "It lasts one year and covers manufacturing defects.",
             "This chunk says how long the electronics warranty lasts."),
    "AP-1": ("Account > Password reset", "Use the link on the sign in page.",
             "This chunk says how to reset a forgotten password."),
}
QUERIES = [("refund window", "RW-1"), ("reset my password", "AP-1"),
           ("how many days to ask for a refund", "RW-1")]
STOP = {"a", "for", "how", "my", "the", "to", "on", "in", "of", "it"}


def words(text: str) -> set:
    found = re.findall(r"[a-z0-9]+", text.casefold())
    return {w[:-1] if w.endswith("s") and len(w) > 3 else w for w in found} - STOP


def indexed_text(cid: str, mode: str) -> str:
    path, text, context = CHUNKS[cid]
    return {"plain": text, "header": f"{path}. {text}", "context": f"{path}. {context} {text}"}[mode]


def search(query: str, mode: str) -> str:
    scored = [(len(words(query) & words(indexed_text(cid, mode))), cid) for cid in CHUNKS]
    score, best = sorted(scored, key=lambda s: (-s[0], s[1]))[0]
    return best if score > 0 else "none"


if __name__ == "__main__":
    for mode in ("plain", "header", "context"):
        found = [search(query, mode) for query, _ in QUERIES]
        hits = sum(f == gold for f, (_, gold) in zip(found, QUERIES))
        print(f"{mode:8} top1={found} hits={hits}/{len(QUERIES)}")
    best = search("refund window", "header")
    print("show:", best, CHUNKS[best][1])
