import threading
import time
from concurrent.futures import ThreadPoolExecutor

PARTS = [
    "Invoice totals rose in March.",
    "Two suppliers changed bank details.",
    "BROKEN part that the provider rejects.",
    "Refunds fell after the new policy.",
    "Late payments cluster on the 30th.",
]
LIMIT = 3
active = 0
peak = 0
lock = threading.Lock()


def summarise(index: int, text: str) -> str:
    global active, peak
    with lock:
        active += 1
        peak = max(peak, active)
    try:
        time.sleep(0.05)  # stands for the model latency
        if "BROKEN" in text:
            raise RuntimeError("provider rejected the request")
        return f"part {index}: " + " ".join(text.split()[:3]).lower()
    finally:
        with lock:
            active -= 1


def map_parts(parts: list) -> list:
    def safe(item):
        index, text = item
        try:
            return {"index": index, "ok": True, "summary": summarise(index, text)}
        except Exception as error:
            return {"index": index, "ok": False, "error": str(error)}

    with ThreadPoolExecutor(max_workers=LIMIT) as pool:
        return list(pool.map(safe, enumerate(parts)))  # map keeps the input order


def reduce_results(results: list) -> dict:
    done = sorted((r for r in results if r["ok"]), key=lambda r: r["index"])
    missing = [r["index"] for r in results if not r["ok"]]
    return {
        "merged": " | ".join(r["summary"] for r in done),
        "coverage": f"{len(done)}/{len(results)}",
        "missing": missing,
        "complete": not missing,
    }


if __name__ == "__main__":
    results = map_parts(PARTS)
    print([r["index"] for r in results], "peak concurrency:", peak)
    report = reduce_results(results)
    print("merged:", report["merged"])
    print("coverage:", report["coverage"], "missing:", report["missing"], "complete:", report["complete"])
