def result_for(reply: dict, expected_id: int) -> object:
    if reply.get("jsonrpc") != "2.0" or reply.get("id") != expected_id:
        raise ValueError("Response does not match request")
    if "error" in reply:
        raise RuntimeError("RPC call failed")
    return reply["result"]

print(result_for({"jsonrpc": "2.0", "id": 41, "result": 7}, 41))
