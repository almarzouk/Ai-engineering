import re

# Ranked best first. tokens is a fixed example count, pos is the chunk position inside its document.
RANKED = [
    {"id": "R-2", "doc": "refunds", "pos": 2, "tokens": 60, "text": "Refunds are paid to the original payment method within 5 business days."},
    {"id": "R-1", "doc": "refunds", "pos": 1, "tokens": 40, "text": "Refunds are available within 30 days of delivery."},
    {"id": "F-4", "doc": "faq", "pos": 4, "tokens": 40, "text": "Refunds are available within 30 days after delivery."},
    {"id": "S-2", "doc": "shipping", "pos": 2, "tokens": 70, "text": "International orders ship with tracking and take 7 to 14 business days."},
    {"id": "W-1", "doc": "warranty", "pos": 1, "tokens": 90, "text": "Electronics carry a one year warranty against manufacturing defects."},
    {"id": "S-1", "doc": "shipping", "pos": 1, "tokens": 50, "text": "Standard shipping takes 3 to 5 business days inside the country."},
]
WINDOW, ANSWER_RESERVE, DUPLICATE_AT = 360, 100, 0.7


def similarity(a: str, b: str) -> float:
    x, y = set(re.findall(r"\w+", a.casefold())), set(re.findall(r"\w+", b.casefold()))
    return len(x & y) / len(x | y)


def select(ranked: list, budget: int) -> tuple:
    chosen, skipped, used = [], [], 0
    for chunk in ranked:
        if any(similarity(chunk["text"], kept["text"]) >= DUPLICATE_AT for kept in chosen):
            skipped.append((chunk["id"], "duplicate"))
        elif used + chunk["tokens"] > budget:
            skipped.append((chunk["id"], "budget"))
        else:
            chosen.append(chunk)
            used += chunk["tokens"]
    return chosen, skipped, used


def merge(chosen: list) -> list:
    blocks = []
    for chunk in chosen:  # rank order, so blocks keep their best rank
        for block in blocks:
            if block["doc"] == chunk["doc"] and any(abs(c["pos"] - chunk["pos"]) == 1 for c in block["chunks"]):
                block["chunks"].append(chunk)
                break
        else:
            blocks.append({"doc": chunk["doc"], "chunks": [chunk]})
    return blocks


def edge_order(blocks: list) -> list:
    return blocks[0::2] + blocks[1::2][::-1]  # best block first, second best last


if __name__ == "__main__":
    budget = WINDOW - ANSWER_RESERVE
    chosen, skipped, used = select(RANKED, budget)
    print("selected:", " ".join(c["id"] for c in chosen))
    print("skipped:", ", ".join(f"{cid} ({why})" for cid, why in skipped))
    for block in edge_order(merge(chosen)):
        ordered = sorted(block["chunks"], key=lambda c: c["pos"])
        print(f"block {block['doc']}: {'+'.join(c['id'] for c in ordered)} = {sum(c['tokens'] for c in ordered)} tokens")
    print(f"tokens: {used}/{budget} (answer reserve {ANSWER_RESERVE} of window {WINDOW})")
