def passes(expected: dict, response: dict) -> bool:
    if expected["chunk_id"] is None:
        return response == {"status": "insufficient_evidence"}
    citation = response.get("citation", {})
    quote = response.get("quote", "")
    return (
        response.get("status") == "answered"
        and citation.get("chunk_id") == expected["chunk_id"]
        and expected["required_fragment"] in quote
    )

if __name__ == "__main__":
    grounded = {"chunk_id": "P-1", "required_fragment": "receipt"}
    quote = {"status": "answered", "quote": "Keep the receipt.", "citation": {"chunk_id": "P-1"}}
    no_evidence = {"chunk_id": None}
    missing = {"status": "insufficient_evidence"}
    print(passes(grounded, quote), passes(no_evidence, missing), passes(grounded, missing))
