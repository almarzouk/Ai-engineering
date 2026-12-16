import hashlib


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:8]


def plan_sync(source: dict, index: dict, model: str) -> list:
    plan = []
    for doc_id in sorted(source):
        entry = index.get(doc_id)
        if entry is None:
            plan.append(("insert", doc_id))
        elif entry["hash"] != content_hash(source[doc_id]):
            plan.append(("update", doc_id))
        elif entry["model"] != model:
            plan.append(("re-embed", doc_id))
    plan += [("delete", doc_id) for doc_id in sorted(set(index) - set(source))]
    return plan


def fake_embed(model: str, text: str) -> list:
    digest = hashlib.sha256(f"{model}|{text}".encode("utf-8")).digest()
    return [round(b / 255, 2) for b in digest[:3]]


def apply_plan(plan: list, source: dict, index: dict, model: str) -> None:
    for action, doc_id in plan:
        if action == "delete":
            del index[doc_id]
        else:
            text = source[doc_id]
            index[doc_id] = {"hash": content_hash(text), "model": model, "vector": fake_embed(model, text)}


def can_switch(source: dict, index: dict, model: str) -> bool:
    return not plan_sync(source, index, model) and {e["model"] for e in index.values()} == {model}


if __name__ == "__main__":
    source = {"d1": "Refunds take 14 days.", "d2": "Shipping is free.", "d3": "Gift cards expire.", "d4": "Reset your password."}
    index = {}
    apply_plan(plan_sync(source, index, "embed-v1"), source, index, "embed-v1")
    print("first run: ", len(index), "documents indexed, next plan:", plan_sync(source, index, "embed-v1"))

    source["d2"] = "Shipping is free above 50 dollars."  # edited
    del source["d3"]                                      # deleted at the source
    source["d5"] = "Invoices are monthly."                # new
    plan = plan_sync(source, index, "embed-v1")
    print("after edits:", plan)
    apply_plan(plan, source, index, "embed-v1")
    print("second run:", plan_sync(source, index, "embed-v1"))

    print("same index, new model would plan:", [a for a, _ in plan_sync(source, index, "embed-v2")])
    new_index = {}
    full = plan_sync(source, new_index, "embed-v2")
    apply_plan(full[:2], source, new_index, "embed-v2")
    print("new index half built, switch ready:", can_switch(source, new_index, "embed-v2"))
    apply_plan(plan_sync(source, new_index, "embed-v2"), source, new_index, "embed-v2")
    print("new index complete, switch ready:", can_switch(source, new_index, "embed-v2"))
