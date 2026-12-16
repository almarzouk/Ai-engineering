import hashlib
from collections import Counter

REGISTRY = {  # versioned prompts, deployed as data
    "support-answer": {
        "v1": {"text": "Answer briefly.", "model": "example-model"},
        "v2": {"text": "Answer briefly and cite the document id.", "model": "example-model"},
    }
}
CONFIG = {"support-answer": {"stable": "v1", "candidate": "v2", "percent": 20, "kill_switch": False}}
MIN_SAMPLES = 300  # per version, an example threshold


def bucket(name: str, user_id: str) -> int:
    digest = hashlib.sha256(f"{name}:{user_id}".encode()).digest()
    return int.from_bytes(digest[:8], "big") % 100  # stable across processes, unlike hash()


def choose(name: str, user_id: str, config: dict = CONFIG) -> str:
    cfg = config[name]
    if cfg["kill_switch"] or bucket(name, user_id) >= cfg["percent"]:
        return cfg["stable"]
    return cfg["candidate"]


def simulated_success(version: str, user_id: str) -> bool:
    rate = {"v1": 80, "v2": 86}[version]  # invented quality, to have something to compare
    return bucket("outcome:" + version, user_id) < rate


def run_requests(ids, config: dict = CONFIG) -> list:
    log = []
    for user_id in ids:
        version = choose("support-answer", user_id, config)
        log.append({"user": user_id, "prompt": "support-answer", "version": version,
                    "ok": simulated_success(version, user_id)})
    return log


def shadow(name: str, user_id: str, run, config: dict = CONFIG) -> tuple:
    """Serve the stable version; run the candidate on the same input and only log its output."""
    cfg = config[name]
    served = run(cfg["stable"], user_id)
    return served, {"version": cfg["candidate"], "shadow": True, "output": run(cfg["candidate"], user_id)}


def summarize(log: list) -> str:
    lines = []
    for version in sorted({row["version"] for row in log}):
        rows = [row for row in log if row["version"] == version]
        rate = sum(row["ok"] for row in rows) / len(rows)
        verdict = "enough samples" if len(rows) >= MIN_SAMPLES else "keep collecting"
        lines.append(f"{version}: n={len(rows)} ok={rate:.1%} -> {verdict}")
    return "\n".join(lines)


if __name__ == "__main__":
    ids = [f"user-{i}" for i in range(1000)]
    print("split", dict(sorted(Counter(choose("support-answer", i) for i in ids).items())))
    wide = {"support-answer": {**CONFIG["support-answer"], "percent": 50}}
    early = {i for i in ids if choose("support-answer", i) == "v2"}
    later = {i for i in ids if choose("support-answer", i, wide) == "v2"}
    print("sticky when widening 20 -> 50:", early <= later, len(early), "->", len(later))
    print(summarize(run_requests(ids)))
    print(summarize(run_requests(ids, wide)))
    print("shadow:", shadow("support-answer", "user-7", lambda v, u: f"{v} reply for {u}"))
    off = {"support-answer": {**CONFIG["support-answer"], "kill_switch": True}}
    print("kill switch:", dict(Counter(choose("support-answer", i, off) for i in ids)))
