from collections import defaultdict

# (question id, gold chunk ids, retrieved ids, ids that reached the context, outcome)
# outcome: ok = supported answer or correct abstention, wrong = answer unsupported or incorrect, abstain = refused
RECORDS = [
    ("q1", {"R-1"}, ["R-1", "R-2"], ["R-1", "R-2"], "ok"),
    ("q2", {"R-2"}, ["R-1", "S-1"], ["R-1", "S-1"], "wrong"),
    ("q3", {"S-2"}, ["S-1", "S-2"], ["S-1"], "wrong"),
    ("q4", {"W-1"}, ["W-1"], ["W-1"], "wrong"),
    ("q5", {"A-1"}, ["A-1"], ["A-1"], "abstain"),
    ("q6", set(), ["R-1"], ["R-1"], "ok"),
    ("q7", {"R-3"}, ["S-1", "S-2"], ["S-1", "S-2"], "abstain"),
    ("q8", {"S-1", "S-2"}, ["S-1", "S-2", "R-1"], ["S-1", "S-2"], "ok"),
    ("q9", set(), ["W-1"], ["W-1"], "wrong"),
    ("q10", {"R-2"}, ["R-2"], ["R-2"], "wrong"),
]
FIXES = {
    "retrieval_miss": "query rewriting, expansion, chunk headers, hybrid search",
    "cut_by_context": "ranking, budget, deduplication, order",
    "false_abstain": "evidence threshold, prompt wording",
    "generation_error": "prompt, citation check, stronger model",
}


def classify(gold: set, retrieved: list, context: list, outcome: str) -> str:
    if gold and not gold <= set(retrieved):
        return "retrieval_miss"
    if gold and not gold <= set(context):
        return "cut_by_context"
    if outcome == "abstain" and gold:
        return "false_abstain"
    return "generation_error" if outcome == "wrong" else "ok"


def diagnose(records: list) -> dict:
    groups = defaultdict(list)
    for qid, gold, retrieved, context, outcome in records:
        groups[classify(gold, retrieved, context, outcome)].append(qid)
    return groups


if __name__ == "__main__":
    groups = diagnose(RECORDS)
    print(f"ok: {len(groups['ok'])}/{len(RECORDS)}")
    for name, fix in FIXES.items():
        print(f"{name}: {len(groups[name])} {groups[name]} -> {fix}")
    first = next((name for name in FIXES if groups[name]), None)
    print("fix first:", first)
