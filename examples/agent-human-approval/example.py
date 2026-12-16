import hashlib
import json

RISK = {"order_status": "read", "update_address": "write", "refund_order": "irreversible"}
TTL = 10
CALLS = [("c1", "order_status", {"order_id": "A-17"}), ("c2", "refund_order", {"order_id": "A-17", "amount": 40})]


def fake_model(messages: list) -> dict:  # turn 1 asks for tools, turn 2 reads the last result
    if messages[-1]["role"] == "user":
        calls = [{"id": i, "type": "function", "function": {"name": n, "arguments": json.dumps(a)}} for i, n, a in CALLS]
        return {"role": "assistant", "content": None, "tool_calls": calls}
    failed = "error" in messages[-1]["content"]
    return {"role": "assistant", "content": "No refund was made." if failed else "The refund was made."}


def args_hash(name: str, args: dict) -> str:
    return hashlib.sha256(json.dumps([name, args], sort_keys=True).encode()).hexdigest()[:12]


def execute(name: str, args: dict) -> dict:
    return {"status": "shipped"} if name == "order_status" else {"refunded": args["amount"]}


def process(state: dict, calls: list, now: int) -> dict:
    for position, call in enumerate(calls):
        name, args = call["function"]["name"], json.loads(call["function"]["arguments"])
        if name not in RISK or not isinstance(args.get("order_id"), str):
            result = {"error": "invalid call"}
        elif RISK[name] == "read":
            result = execute(name, args)
        else:  # write or irreversible: stop and keep the exact validated call
            state["pending"] = {"call_id": call["id"], "name": name, "args": args, "hash": args_hash(name, args),
                                "expires": now + TTL, "rest": calls[position + 1:]}
            state["audit"].append(f"paused {name} {state['pending']['hash']}")
            return {"status": "awaiting_approval", "tool": name, "args": args, "hash": state["pending"]["hash"]}
        state["messages"].append({"role": "tool", "tool_call_id": call["id"], "content": json.dumps(result)})
        state["audit"].append(f"ran {name}")
    reply = fake_model(state["messages"])
    state["messages"].append(reply)
    return {"status": "done", "answer": reply["content"]}


def start(question: str, now: int = 0) -> tuple:
    state = {"messages": [{"role": "user", "content": question}], "pending": None, "audit": []}
    state["messages"].append(fake_model(state["messages"]))
    return state, process(state, state["messages"][-1]["tool_calls"], now)


def resume(state: dict, decision: str, approved_hash: str, now: int) -> dict:
    pending = state["pending"]
    if pending is None or approved_hash != pending["hash"]:
        state["audit"].append("refused: no matching pending call")
        raise PermissionError("No pending call matches the approved hash")
    state["pending"] = None
    if now > pending["expires"]:
        result, note = {"error": "approval expired"}, "expired"
    elif decision == "approve":
        result, note = execute(pending["name"], pending["args"]), "approved"
    else:
        result, note = {"error": "rejected by reviewer"}, "rejected"
    state["audit"].append(f"{note} {pending['name']}")
    state["messages"].append({"role": "tool", "tool_call_id": pending["call_id"], "content": json.dumps(result)})
    return process(state, pending["rest"], now)


if __name__ == "__main__":
    state, paused = start("Refund order A-17")
    print(paused["status"], paused["tool"], paused["args"], paused["hash"])
    try:
        resume(state, "approve", args_hash("refund_order", {"order_id": "A-17", "amount": 400}), now=5)
    except PermissionError as error:
        print("refused:", error)
    print("approve:", resume(state, "approve", paused["hash"], now=5)["answer"])
    print(state["audit"])
    state, paused = start("Refund order A-17")
    print("reject:", resume(state, "reject", paused["hash"], now=5)["answer"])
    state, paused = start("Refund order A-17")
    print("late:", resume(state, "approve", paused["hash"], now=11)["answer"])
