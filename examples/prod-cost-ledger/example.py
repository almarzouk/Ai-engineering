from collections import defaultdict
from decimal import Decimal

PRICES = {  # USD per 1M tokens, versioned. Example numbers, not real prices.
    "2026-01": {"example-large": {"input": "3.00", "cached_input": "0.30", "output": "15.00"},
                "example-small": {"input": "0.20", "cached_input": "0.02", "output": "0.80"}},
    "2026-03": {"example-large": {"input": "2.50", "cached_input": "0.25", "output": "12.00"},
                "example-small": {"input": "0.20", "cached_input": "0.02", "output": "0.80"}},
}
BUDGETS = {"acme": Decimal("0.07"), "globex": Decimal("0.02")}  # USD per month, example
ALERT_AT = Decimal("0.8")


def cost(model: str, version: str, uncached: int, cached: int, output: int) -> Decimal:
    p = {k: Decimal(v) for k, v in PRICES[version][model].items()}
    return (uncached * p["input"] + cached * p["cached_input"] + output * p["output"]) / 1_000_000


def entry(request_id, tenant, feature, response, version) -> dict:
    usage = response["usage"]  # taken from the response, never estimated
    cached = usage["input_tokens_details"]["cached_tokens"]  # a subset of input_tokens
    uncached = usage["input_tokens"] - cached
    return {"request_id": request_id, "tenant": tenant, "feature": feature, "model": response["model"],
            "price_version": version, "uncached": uncached, "cached": cached, "output": usage["output_tokens"],
            "cost": cost(response["model"], version, uncached, cached, usage["output_tokens"])}


def total_by(ledger, key) -> dict:
    totals = defaultdict(Decimal)
    for row in ledger:
        totals[row[key]] += row["cost"]
    return dict(totals)


def budget_state(ledger, tenant) -> str:
    spent = total_by(ledger, "tenant").get(tenant, Decimal(0))
    if spent >= BUDGETS[tenant]:
        return "blocked"
    return "alert" if spent >= BUDGETS[tenant] * ALERT_AT else "ok"


def reply(model, input_tokens, cached, output_tokens) -> dict:
    return {"model": model, "usage": {"input_tokens": input_tokens, "output_tokens": output_tokens,
                                      "input_tokens_details": {"cached_tokens": cached}}}


if __name__ == "__main__":
    ledger = [
        entry("r1", "acme", "qa", reply("example-large", 12000, 4000, 300), "2026-01"),
        entry("r2", "acme", "qa", reply("example-large", 30000, 20000, 500), "2026-03"),
        entry("r3", "acme", "triage", reply("example-small", 900, 0, 20), "2026-03"),
        entry("r4", "globex", "qa", reply("example-large", 8000, 0, 400), "2026-03"),
    ]
    for row in ledger:
        print(row["request_id"], row["price_version"], row["uncached"], row["cached"], row["output"], f"{row['cost']:.6f}")
    print("by feature", {k: f"{v:.6f}" for k, v in total_by(ledger, "feature").items()})
    print("by tenant", {k: f"{v:.6f}" for k, v in total_by(ledger, "tenant").items()})
    print({t: budget_state(ledger, t) for t in BUDGETS})
    print("r1 at the new prices", f"{cost('example-large', '2026-03', 8000, 4000, 300):.6f}")
    print(0.1 + 0.2 == 0.3, Decimal("0.1") + Decimal("0.2") == Decimal("0.3"))
