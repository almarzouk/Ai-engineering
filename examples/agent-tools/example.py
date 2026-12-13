def dispatch(tool: str, document: str, visible: dict[str, str]) -> str:
    if tool != "lookup_status":
        raise ValueError("Unknown tool")
    if document not in visible:
        raise LookupError("Document unavailable")
    return visible[document]

print(dispatch("lookup_status", "D-1", {"D-1": "ready"}))
