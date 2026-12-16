def update(document: dict, expected: str, title: str) -> int:
    if expected != f'"{document["revision"]}"':
        return 412
    document["title"] = title
    document["revision"] += 1
    return 200

if __name__ == "__main__":
    document = {"title": "Original", "revision": 1}
    first = update(document, '"1"', "Updated once")
    stale = update(document, '"1"', "Stale edit")
    assert document["title"] == "Updated once"
    print(first, stale, f'"{document["revision"]}"')
