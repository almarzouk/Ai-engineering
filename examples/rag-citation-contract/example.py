def cite(quote: str, identifier: str, evidence: dict) -> dict:
    item = evidence.get(identifier)
    if item is None or not quote.strip() or quote not in item["text"]:
        raise ValueError("Citation is not grounded in supplied evidence")
    return {"quote": quote, "file": item["file"], "page": item["page"], "chunk_id": identifier}

if __name__ == "__main__":
    evidence = {"P-2": {"file": "policy.pdf", "page": 2, "text": "Returns require a receipt."}}
    result = cite("require a receipt", "P-2", evidence)
    for quote, identifier in [("before 45 days", "P-2"), ("require a receipt", "P-7")]:
        try:
            cite(quote, identifier, evidence)
        except ValueError:
            continue
        raise AssertionError("Invalid citation accepted")
    print(f"{result['file']}:{result['page']}")
