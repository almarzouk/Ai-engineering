SCENARIO = {
    "users": 2000, "requests_per_user": 6, "active_hours": 8, "peak_factor": 3.0,
    "retry_factor": 1.1, "price_in": 3.0, "price_out": 15.0,
    "limit_rpm": 500, "limit_input_tpm": 300000,
}
MIX = {  # type: (share of requests, input tokens, output tokens)
    "chat": (0.7, 1800, 350),
    "summary": (0.2, 6000, 600),
    "extract": (0.1, 2500, 150),
}


def estimate(s: dict, mix: dict, in_scale: float = 1.0, out_scale: float = 1.0) -> dict:
    requests = s["users"] * s["requests_per_user"] * s["retry_factor"]
    tokens_in = sum(requests * share * tin for share, tin, _ in mix.values()) * in_scale
    tokens_out = sum(requests * share * tout for share, _, tout in mix.values()) * out_scale
    daily = (tokens_in * s["price_in"] + tokens_out * s["price_out"]) / 1_000_000
    minutes = s["active_hours"] * 60
    return {
        "requests": requests, "tokens_in": tokens_in, "tokens_out": tokens_out,
        "daily_cost": daily, "monthly_cost": daily * 30,
        "peak_rpm": requests / minutes * s["peak_factor"],
        "peak_input_tpm": tokens_in / minutes * s["peak_factor"],
    }


def show(label: str, e: dict, s: dict) -> None:
    print(f"{label}: ${e['monthly_cost']:,.0f}/month, peak {e['peak_rpm']:.0f} rpm "
          f"({e['peak_rpm'] / s['limit_rpm']:.0%} of limit), "
          f"{e['peak_input_tpm']:,.0f} input tpm ({e['peak_input_tpm'] / s['limit_input_tpm']:.0%} of limit)")


if __name__ == "__main__":
    base = estimate(SCENARIO, MIX)
    print(f"requests/day {base['requests']:,.0f}, input {base['tokens_in']:,.0f}, output {base['tokens_out']:,.0f}")
    out_share = base["tokens_out"] * SCENARIO["price_out"] / (base["daily_cost"] * 1_000_000)
    print(f"output is {base['tokens_out'] / (base['tokens_in'] + base['tokens_out']):.0%} of tokens, {out_share:.0%} of cost")
    show("base", base, SCENARIO)
    show("output x2", estimate(SCENARIO, MIX, out_scale=2.0), SCENARIO)
    show("context x1.5", estimate(SCENARIO, MIX, in_scale=1.5), SCENARIO)
