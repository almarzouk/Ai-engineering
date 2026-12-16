import math
import random
from statistics import NormalDist

Z95 = NormalDist().inv_cdf(0.95)
STAGES = {  # name: (p50 ms, p95 ms), example values
    "auth": (20, 40), "embed": (60, 120), "vector": (40, 150), "keyword": (30, 90),
    "rerank": (120, 300), "first_token": (500, 1400), "generate": (3000, 4500),
    "generate_short": (1800, 2700), "validate": (15, 30),
}
DESIGNS = {  # each step is a list of stages that run in parallel
    "A sequential": [["auth"], ["embed"], ["vector"], ["keyword"], ["rerank"],
                     ["first_token"], ["generate"], ["validate"]],
    "B parallel": [["auth", "embed"], ["vector", "keyword"], ["rerank"],
                   ["first_token"], ["generate"], ["validate"]],
    "C parallel+short": [["auth", "embed"], ["vector", "keyword"], ["rerank"],
                         ["first_token"], ["generate_short"], ["validate"]],
}
BUDGET_TOTAL, BUDGET_TTFT = 5000, 1700


def draw(n: int = 20000, seed: int = 7) -> dict:
    rng = random.Random(seed)
    out = {}
    for name, (p50, p95) in STAGES.items():
        sigma = math.log(p95 / p50) / Z95
        out[name] = [p50 * math.exp(sigma * NormalDist().inv_cdf(rng.random())) for _ in range(n)]
    return out


def percentile(values: list, q: float) -> float:
    return sorted(values)[int(len(values) * q) - 1]


def evaluate(steps: list, samples: dict, upto: str = "") -> dict:
    kept = []
    for step in steps:
        kept.append(step)
        if upto in step:
            break
    p50 = sum(max(STAGES[s][0] for s in step) for step in kept)
    p95 = sum(max(STAGES[s][1] for s in step) for step in kept)
    n = len(samples["auth"])
    sim = [sum(max(samples[s][i] for s in step) for step in kept) for i in range(n)]
    return {"sum_p50": p50, "sum_p95": p95, "sim_p95": percentile(sim, 0.95)}


if __name__ == "__main__":
    samples = draw()
    for name, steps in DESIGNS.items():
        total = evaluate(steps, samples)
        ttft = evaluate(steps, samples, upto="first_token")
        ok = total["sim_p95"] <= BUDGET_TOTAL and ttft["sim_p95"] <= BUDGET_TTFT
        print(f"{name:17} total p50 {total['sum_p50']:5} p95 {total['sum_p95']:5} sim {total['sim_p95']:5.0f}"
              f" | first token p95 {ttft['sum_p95']:5} sim {ttft['sim_p95']:5.0f} -> {'OK' if ok else 'OVER'}")
    used = {s for step in DESIGNS["A sequential"] for s in step}
    worst = max(used, key=lambda s: STAGES[s][1])
    share = STAGES[worst][1] / evaluate(DESIGNS["A sequential"], samples)["sum_p95"]
    print(f"largest p95 stage: {worst} = {share:.0%} of design A total")
