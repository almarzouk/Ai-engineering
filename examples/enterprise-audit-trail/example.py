import copy
import hashlib
import json

GENESIS = "0" * 64


def entry_hash(body: dict, prev_hash: str) -> str:
    payload = json.dumps(body, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256((prev_hash + payload).encode("utf-8")).hexdigest()


def append(log: list, **fields) -> None:
    body = dict(fields, seq=len(log))
    prev = log[-1]["hash"] if log else GENESIS
    log.append({"body": body, "prev": prev, "hash": entry_hash(body, prev)})


def verify(log: list, anchor: str = "") -> str:
    prev = GENESIS
    for index, entry in enumerate(log):
        if entry["body"]["seq"] != index or entry["prev"] != prev:
            return f"broken at {index}"
        if entry_hash(entry["body"], prev) != entry["hash"]:
            return f"broken at {index}"
        prev = entry["hash"]
    if anchor and prev != anchor:
        return "head differs from anchor"
    return "ok"


def build_log() -> list:
    log = []
    base = {"tenant": "acme", "actor": "user-17", "model": "m-example", "prompt_version": "v3"}
    append(log, ts="2026-01-05T09:00:00Z", on_behalf_of="user-17", action="answer",
           resource="invoice:A-7", decision="allow", content_ref="blob:91f2", **base)
    append(log, ts="2026-01-05T09:01:00Z", on_behalf_of="user-17", action="export",
           resource="invoice:B-2", decision="deny", content_ref="blob:77c0", **base)
    append(log, ts="2026-01-05T09:02:00Z", on_behalf_of="user-17", action="answer",
           resource="invoice:A-9", decision="allow", content_ref="blob:5d13", **base)
    return log


if __name__ == "__main__":
    log = build_log()
    anchor = log[-1]["hash"]
    print("head", anchor[:12])
    print("intact:", verify(log, anchor))

    edited = copy.deepcopy(log)
    edited[1]["body"]["decision"] = "allow"
    print("edited decision:", verify(edited, anchor))

    removed = log[:1] + log[2:]
    print("removed middle entry:", verify(removed, anchor))

    truncated = log[:2]
    print("truncated tail, no anchor:", verify(truncated))
    print("truncated tail, with anchor:", verify(truncated, anchor))
