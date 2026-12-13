def reconcile(rows: list[tuple[str, int]]) -> tuple[dict, list]:
    accepted = {}
    duplicates = []
    for line, (identifier, cents) in enumerate(rows, start=1):
        if identifier in accepted:
            duplicates.append(line)
            continue
        accepted[identifier] = cents
    return accepted, duplicates

print(reconcile([("A", 100), ("A", 200), ("B", 300)]))
