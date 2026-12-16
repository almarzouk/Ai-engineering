import math
import random
import re

RATES = {  # example behaviour per window: probability of each event for one interaction
    "baseline": {"feedback": 0.15, "up": 0.80, "retry": 0.08, "edit": 0.20, "escalate": 0.05, "abstain": 0.10},
    "current": {"feedback": 0.14, "up": 0.68, "retry": 0.18, "edit": 0.21, "escalate": 0.06, "abstain": 0.11},
}
METRICS = ["retry", "edit", "escalate", "abstain"]


def make_log(n: int = 400, seed: int = 3) -> list:
    rng = random.Random(seed)  # stands in for a fixed export of the interaction log
    log = []
    for window, p in RATES.items():
        for i in range(n):
            rated = rng.random() < p["feedback"]
            log.append({"id": f"{window[0]}{i:03d}", "window": window,
                        "feedback": ("up" if rng.random() < p["up"] else "down") if rated else None,
                        "retry": rng.random() < p["retry"], "edit": rng.random() < p["edit"],
                        "escalate": rng.random() < p["escalate"], "abstain": rng.random() < p["abstain"]})
    return log


def wilson_lower(passed: int, total: int, z: float = 1.96) -> float:
    p, scale = passed / total, 1 + z * z / total
    centre = (p + z * z / (2 * total)) / scale
    return centre - z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / scale


def summarize(rows: list) -> dict:
    rated = [r for r in rows if r["feedback"]]
    ups = sum(r["feedback"] == "up" for r in rated)
    out = {"n": len(rows), "rated": len(rated), "up": ups, "sat_low": wilson_lower(ups, len(rated))}
    out.update({m: sum(r[m] for r in rows) for m in METRICS})
    return out


def drift_z(x1: int, n1: int, x2: int, n2: int) -> float:  # two-proportion z with a pooled rate
    pooled = (x1 + x2) / (n1 + n2)
    return (x2 / n2 - x1 / n1) / math.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n2))


def label(r: dict) -> str:  # one stratum per interaction, most serious first
    return "escalated" if r["escalate"] else "thumbs_down" if r["feedback"] == "down" else "retried" if r["retry"] else "other"


def review_sample(rows: list, per_stratum: int = 2, seed: int = 9) -> dict:
    rng, groups = random.Random(seed), {}
    for r in rows:
        groups.setdefault(label(r), []).append(r["id"])
    return {k: sorted(groups[k], key=lambda _: rng.random())[:per_stratum] for k in sorted(groups)}


def redact(text: str) -> str:
    return re.sub(r"\d{4,}", "<number>", re.sub(r"\S+@\S+", "<email>", text))


if __name__ == "__main__":
    log = make_log()
    base, cur = (summarize([r for r in log if r["window"] == w]) for w in ("baseline", "current"))
    for name, s in (("baseline", base), ("current", cur)):
        print(f"{name:8} n={s['n']} rated={s['rated']} ({s['rated'] / s['n']:.0%}) up={s['up']} sat_low={s['sat_low']:.2f}"
              f" retry={s['retry']} edit={s['edit']} escalate={s['escalate']} abstain={s['abstain']}")
    for m in METRICS:
        z = drift_z(base[m], base["n"], cur[m], cur["n"])
        print(f"{m:8} {base[m] / base['n']:.3f} -> {cur[m] / cur['n']:.3f} z={z:+.2f} {'ALERT' if abs(z) >= 2.58 else 'ok'}")
    print("review sample:", review_sample([r for r in log if r["window"] == "current"]))
    print(redact("Refund to ana@example.com, card 4111111111111111 failed"))
