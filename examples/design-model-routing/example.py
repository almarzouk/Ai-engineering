COST = {"small": 0.2, "large": 2.0}  # example cost in cents per attempt
# (kind, passes validation on small, passes validation on large)
REQUESTS = (
    [("easy", True, True)] * 12
    + [("medium", False, True)] * 5
    + [("hard", False, False)] * 2
    + [("odd", True, False)]
)
PLANS = {
    "always-large": ["large"],
    "always-small": ["small"],
    "routed": ["small", "large"],
}


def attempt(request: tuple, tier: str) -> bool:
    return request[1] if tier == "small" else request[2]


def run_request(request: tuple, plan: list) -> tuple:
    cost, tries = 0.0, 0
    for tier in plan:
        cost += COST[tier]
        tries += 1
        if attempt(request, tier):
            return cost, True, tries
    return cost, False, tries


def run_plan(plan: list) -> dict:
    results = [run_request(r, plan) for r in REQUESTS]
    total = sum(cost for cost, _, _ in results)
    done = sum(1 for _, ok, _ in results if ok)
    return {
        "cost": total, "done": done, "per_task": total / done if done else float("inf"),
        "escalated": sum(1 for _, _, tries in results if tries > 1),
    }


if __name__ == "__main__":
    for name, plan in PLANS.items():
        r = run_plan(plan)
        print(f"{name:13} cost {r['cost']:5.1f} done {r['done']:2}/{len(REQUESTS)} "
              f"cost/task {r['per_task']:.2f} escalated {r['escalated']}")
    enough = [n for n, p in PLANS.items() if run_plan(p)["done"] / len(REQUESTS) >= 0.85]
    print("cheapest plan with at least 85% done:", min(enough, key=lambda n: run_plan(PLANS[n])["cost"]))
    break_even = COST["small"] / COST["large"]
    small_rate = sum(1 for r in REQUESTS if r[1]) / len(REQUESTS)
    print(f"routing beats always-large when small passes more than {break_even:.0%}; here {small_rate:.0%}")
