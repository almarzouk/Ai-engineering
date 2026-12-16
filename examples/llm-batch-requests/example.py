import json
import tempfile
from pathlib import Path

TICKETS = {
    "ticket-001": "I was charged twice for order 1182.",
    "ticket-002": "My parcel has not arrived after ten days.",
    "ticket-003": "The kettle arrived broken, I want to send it back.",
    "ticket-004": "Where can I download my invoice?",
}
SYSTEM = "Classify the ticket as billing, shipping, returns or other. Reply with one word."


def write_input(path: Path, tickets: dict, model: str) -> int:
    with path.open("w", encoding="utf-8") as file:
        for custom_id, text in tickets.items():
            body = {"model": model, "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": text}]}
            line = {"custom_id": custom_id, "method": "POST", "url": "/v1/chat/completions", "body": body}
            file.write(json.dumps(line, ensure_ascii=False) + "\n")
    return len(tickets)


def reply(custom_id: str, label: str) -> dict:
    body = {"choices": [{"message": {"role": "assistant", "content": label}, "finish_reason": "stop"}]}
    return {"id": f"batch_req_{custom_id[-3:]}", "custom_id": custom_id, "response": {"status_code": 200, "body": body}, "error": None}


# Recorded result files: output lines arrive in any order, failed requests are in the error file.
OUTPUT_LINES = [reply("ticket-003", "returns"), reply("ticket-001", "billing"), reply("ticket-004", "billing")]
ERROR_LINES = [{"id": "batch_req_002", "custom_id": "ticket-002", "response": None,
                "error": {"code": "batch_expired", "message": "This request could not be executed before the completion window expired."}}]


def read_jsonl(path: Path) -> list:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def join_results(input_path: Path, output_path: Path, error_path: Path):
    requested = [line["custom_id"] for line in read_jsonl(input_path)]
    done = {line["custom_id"]: line["response"]["body"]["choices"][0]["message"]["content"]
            for line in read_jsonl(output_path) if line["response"]["status_code"] == 200}
    failed = {line["custom_id"]: line["error"]["code"] for line in read_jsonl(error_path)}
    missing = [custom_id for custom_id in requested if custom_id not in done and custom_id not in failed]
    retry = [custom_id for custom_id in requested if custom_id not in done]
    return requested, done, failed, missing, retry


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        print("input lines:", write_input(folder / "input.jsonl", TICKETS, "demo-model"))
        (folder / "output.jsonl").write_text("".join(json.dumps(line) + "\n" for line in OUTPUT_LINES), encoding="utf-8")
        (folder / "errors.jsonl").write_text("".join(json.dumps(line) + "\n" for line in ERROR_LINES), encoding="utf-8")
        print("output order:", [line["custom_id"] for line in read_jsonl(folder / "output.jsonl")])
        requested, done, failed, missing, retry = join_results(
            folder / "input.jsonl", folder / "output.jsonl", folder / "errors.jsonl")
    for custom_id in requested:
        print(f"{custom_id}: {done.get(custom_id) or 'failed (' + failed.get(custom_id, 'missing') + ')'}")
    print(f"succeeded {len(done)}, failed {len(failed)}, missing {len(missing)}")
    print("retry:", retry)
