def tool_outcome(result: dict) -> dict:
    if result.get("isError") is True:
        return {"status": "tool_error"}
    content = result.get("content")
    if not isinstance(content, list) or len(content) != 1:
        raise ValueError("Unexpected content shape")
    item = content[0]
    if not isinstance(item, dict) or item.get("type") != "text" or not isinstance(item.get("text"), str):
        raise ValueError("Expected text content")
    return {"status": "ok", "text": item["text"]}

if __name__ == "__main__":
    success = tool_outcome({"content": [{"type": "text", "text": "pending_review"}]})
    rejected = tool_outcome({"isError": True, "content": [{"type": "text", "text": "Tool rejected input"}]})
    assert "text" not in rejected
    print(success["status"], rejected["status"])
