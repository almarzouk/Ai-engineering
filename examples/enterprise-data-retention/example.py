from datetime import date, timedelta

RETENTION_DAYS = {"cache": 7, "conversations": 90, "memories": 365}


def rec(rid: str, owner: str, source: str, created: str) -> dict:
    return {"id": rid, "owner": owner, "source": source, "created": date.fromisoformat(created)}


def build_stores() -> dict:
    return {
        "documents": [rec("doc-1", "u1", "", "2026-01-02"), rec("doc-2", "u2", "", "2026-01-03")],
        "chunks": [rec("ch-1", "u1", "doc-1", "2026-01-02"), rec("ch-2", "u1", "doc-1", "2026-01-02"),
                   rec("ch-3", "u2", "doc-2", "2026-01-03")],
        "embeddings": [rec("em-1", "u1", "ch-1", "2026-01-02"), rec("em-2", "u1", "ch-2", "2026-01-02"),
                       rec("em-3", "u2", "ch-3", "2026-01-03")],
        "cache": [rec("ca-1", "u1", "ch-1", "2026-03-20"), rec("ca-2", "u2", "ch-3", "2026-03-01")],
        "conversations": [rec("cv-1", "u1", "", "2026-03-10"), rec("cv-2", "u2", "", "2025-11-01"),
                          rec("cv-3", "u3", "", "2025-11-01")],
        "memories": [rec("me-1", "u1", "cv-1", "2026-03-10")],
        "eval_set": [rec("ev-1", "team", "cv-1", "2026-03-11"), rec("ev-2", "team", "cv-2", "2026-03-11")],
    }


def erase(stores: dict, user: str, holds: set) -> dict:
    if user in holds:
        return {"blocked": "legal hold"}
    removed = {name: 0 for name in stores}
    gone = set()
    changed = True
    while changed:
        changed = False
        for name, records in stores.items():
            keep = [r for r in records if r["owner"] != user and r["source"] not in gone]
            if len(keep) != len(records):
                gone.update(r["id"] for r in records if r not in keep)
                removed[name] += len(records) - len(keep)
                stores[name] = keep
                changed = True
    return removed


def sweep(stores: dict, today: date, holds: set) -> dict:
    removed = {name: 0 for name in stores}
    for name, days in RETENTION_DAYS.items():
        cutoff = today - timedelta(days=days)
        keep = [r for r in stores[name] if r["created"] >= cutoff or r["owner"] in holds]
        removed[name] = len(stores[name]) - len(keep)
        stores[name] = keep
    return removed


def remaining(stores: dict, user: str) -> int:
    return sum(1 for records in stores.values() for r in records if r["owner"] == user)


if __name__ == "__main__":
    stores, holds = build_stores(), {"u3"}
    print("erase u3:", erase(stores, "u3", holds))
    erased = erase(stores, "u1", holds)
    swept = sweep(stores, date(2026, 4, 1), holds)
    for name in stores:
        print(f"{name:14} erased={erased[name]} swept={swept[name]} left={len(stores[name])}")
    print("u1 records left:", remaining(stores, "u1"))
    print("eval_set sources:", [r["source"] for r in stores["eval_set"]])
