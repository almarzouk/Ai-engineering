def scoped(candidates, tenant, depth, k):
    return [identifier for identifier, owner in candidates[:depth] if owner == tenant][:k]

if __name__ == "__main__":
    ranked = [("X1", "other"), ("X2", "other"), ("A", "office"), ("B", "office")]
    narrow = scoped(ranked, "office", 2, 2)
    wider = scoped(ranked, "office", 4, 2)
    assert wider == ["A", "B"]
    print(len(narrow), len(wider))
