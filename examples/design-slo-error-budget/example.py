# Counts for a fixed 30-day window and for the last 6 hours (example numbers).
# A degraded fallback answer is "served", so it is good for availability
# and bad for the full-answer objective.
OBJECTIVES = [
    # name, target, window total, window bad, recent total, recent bad
    ("availability", 0.995, 1_200_000, 4_800, 10_000, 120),
    ("latency", 0.95, 1_200_000, 66_000, 10_000, 520),
    ("full_answer", 0.97, 1_200_000, 30_000, 10_000, 400),
    ("grounded", 0.90, 400, 48, 0, 0),
]


def assess(target: float, total: int, bad: int, recent_total: int, recent_bad: int) -> dict:
    allowed = (1 - target) * total
    consumed = bad / allowed
    burn = (recent_bad / recent_total) / (1 - target) if recent_total else None
    return {"actual": 1 - bad / total, "left": 1 - consumed, "burn": burn, "met": bad <= allowed}


def decide(results: dict) -> str:
    exhausted = [n for n, r in results.items() if not r["met"]]
    if exhausted:
        return "freeze feature releases, fix: " + ", ".join(exhausted)
    hot = [n for n, r in results.items() if r["burn"] is not None and r["burn"] >= 2]
    if hot:
        return "hold risky releases, investigate: " + ", ".join(hot)
    return "ship normally"


if __name__ == "__main__":
    results = {}
    for name, target, total, bad, recent_total, recent_bad in OBJECTIVES:
        r = results[name] = assess(target, total, bad, recent_total, recent_bad)
        burn = "n/a" if r["burn"] is None else f"{r['burn']:.1f}"
        print(f"{name:12} target {target:.1%} actual {r['actual']:.2%} "
              f"budget left {r['left']:5.0%} burn {burn:>3} {'met' if r['met'] else 'VIOLATED'}")
    print("decision:", decide(results))
