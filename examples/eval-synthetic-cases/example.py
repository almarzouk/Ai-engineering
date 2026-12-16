import random
import re

INTENTS, COLUMNS = ["refund", "shipping", "invoice"], [("en", True), ("en", False), ("ar", True), ("ar", False)]
REAL = [  # failures found in support logs: (log id, text, intent, language, answerable)
    ("log-0412", "Where is my refund for order A-7?", "refund", "en", True),
    ("log-0431", "متى يصل طلبي رقم B-2؟", "shipping", "ar", True),
    ("log-0475", "Can you refund me in bitcoin?", "refund", "en", False),
]
TEMPLATES = {  # (intent, language, answerable) -> template; the gaps are on purpose
    ("refund", "en", True): "How do I get a refund for order {order}?",
    ("refund", "ar", True): "كيف أسترد مبلغ الطلب {order}؟",
    ("shipping", "en", True): "When will order {order} arrive?",
    ("shipping", "en", False): "Which courier will deliver order {order} next year?",
    ("invoice", "en", True): "Send me the invoice for order {order}.",
    ("invoice", "ar", True): "أرسل لي فاتورة الطلب {order}.",
}
ORDERS = ["A-7", "B-2", "a-7", "C-9"]


def normalize(text: str) -> str:
    return " ".join(re.sub(r"[^\w\s-]", "", text.lower()).split())


def build_cases() -> list:
    cases = [{"text": t, "intent": i, "lang": lang, "answerable": a, "origin": "real", "group": f"{i}-{lang}-{a}"}
             for _log_id, t, i, lang, a in REAL]
    for (intent, lang, answerable), template in TEMPLATES.items():
        for order in ORDERS:
            cases.append({"text": template.format(order=order), "intent": intent, "lang": lang,
                          "answerable": answerable, "origin": "synthetic", "group": f"{intent}-{lang}-{answerable}"})
    seen, unique = set(), []
    for case in cases:  # real cases come first, so a real case wins over a synthetic twin
        key = normalize(case["text"])
        if key not in seen:
            seen.add(key)
            unique.append(case)
    groups = sorted({c["group"] for c in unique})
    # a group = the real and synthetic twins of one cell, and it moves as one; each language keeps one group held out
    heldout = {max(g for g in groups if g.split("-")[1] == lang) for lang in ("en", "ar")}
    for number, case in enumerate(unique, 1):
        case["id"] = f"C-{number:02d}"
        case["split"] = "heldout" if case["group"] in heldout else "dev"
    return unique


def coverage(cases: list) -> tuple:
    rows, empty = [], []
    for intent in INTENTS:
        cells = []
        for lang, answerable in COLUMNS:
            hit = [c for c in cases if (c["intent"], c["lang"], c["answerable"]) == (intent, lang, answerable)]
            real = sum(c["origin"] == "real" for c in hit)
            cells.append(f"{real}r+{len(hit) - real}s" if hit else "-")
            if not hit:
                empty.append(f"{intent}/{lang}/{'answerable' if answerable else 'unanswerable'}")
        rows.append(f"{intent:9}" + " ".join(f"{cell:>7}" for cell in cells))
    return rows, empty


if __name__ == "__main__":
    cases = build_cases()
    print(f"cases: {len(cases)} after removing {len(REAL) + len(TEMPLATES) * len(ORDERS) - len(cases)} duplicates")
    rows, empty = coverage(cases)
    print("coverage       en/yes  en/no  ar/yes  ar/no")
    print("\n".join(rows))
    print("empty cells:", ", ".join(empty))
    print("split:", {s: sum(c["split"] == s for c in cases) for s in ("dev", "heldout")},
          "| held-out languages:", sorted({c["lang"] for c in cases if c["split"] == "heldout"}))
    rng = random.Random(11)
    synthetic = [c for c in cases if c["origin"] == "synthetic"]
    review = sorted(synthetic, key=lambda c: rng.random())[:3]
    print("human review sample:", sorted(c["id"] for c in review))
