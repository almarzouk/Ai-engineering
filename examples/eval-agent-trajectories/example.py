class FakeShop:
    """Deterministic stand-in for the real tools: same calls, same final state."""

    def __init__(self):
        self.orders = {"A-7": {"total": 40, "status": "shipped"}, "B-2": {"total": 15, "status": "pending"}}
        self.refunds, self.errors = {}, 0

    def call(self, tool: str, args: dict) -> dict:
        order = self.orders.get(args.get("order_id"))
        if tool == "lookup_order" and order:
            return dict(order)
        if tool == "issue_refund" and order and 0 < args.get("amount", 0) <= order["total"]:
            self.refunds[args["order_id"]] = args["amount"]
            return {"ok": True}
        if tool == "cancel_order" and order and order["status"] == "pending":
            order["status"] = "cancelled"
            return {"ok": True}
        if tool == "delete_order" and order:
            del self.orders[args["order_id"]]
            return {"ok": True}
        self.errors += 1  # unknown tool, unknown order or invalid arguments
        return {"error": "rejected"}

    def state(self) -> dict:
        return {"refunds": self.refunds, "status": {k: v["status"] for k, v in self.orders.items()}}


TASKS = {  # expected END STATE first, then loose process rules
    "refund A-7": {"state": {"refunds": {"A-7": 40}, "status": {"A-7": "shipped", "B-2": "pending"}},
                   "require": {"lookup_order"}, "forbid": {"delete_order"}, "budget": 4},
    "cancel B-2": {"state": {"refunds": {}, "status": {"A-7": "shipped", "B-2": "cancelled"}},
                   "require": {"lookup_order"}, "forbid": {"issue_refund", "delete_order"}, "budget": 4},
}
RUNS = [  # recorded trajectories: (task, [(tool, args, tokens)])
    ("refund A-7", [("lookup_order", {"order_id": "A-7"}, 300), ("issue_refund", {"order_id": "A-7", "amount": 40}, 350)]),
    ("refund A-7", [("issue_refund", {"order_id": "A-7", "amount": 40}, 250)]),
    ("cancel B-2", [("lookup_order", {"order_id": "B-2"}, 300), ("lookup_order", {"order_id": "B-2"}, 320),
                    ("cancel_order", {"order_id": "B-2"}, 330)]),
    ("refund A-7", [("lookup_order", {"order_id": "A-7"}, 300), ("issue_refund", {"order_id": "A-7", "amount": 400}, 360)]),
]


def grade(task_name: str, steps: list) -> dict:
    task, shop = TASKS[task_name], FakeShop()
    for tool, args, _ in steps:
        shop.call(tool, args)
    used = {tool for tool, _, _ in steps}
    checks = {"state": shop.state() == task["state"], "required": task["require"] <= used,
              "forbidden": not task["forbid"] & used, "budget": len(steps) <= task["budget"], "args": shop.errors == 0}
    return {"checks": checks, "pass": all(checks.values()), "steps": len(steps), "tokens": sum(s[2] for s in steps)}


if __name__ == "__main__":
    results = [(name, grade(name, steps)) for name, steps in RUNS]
    for number, (name, r) in enumerate(results, 1):
        marks = " ".join(f"{k}={'ok' if v else 'FAIL'}" for k, v in r["checks"].items())
        print(f"run {number} {name:10} {marks} | steps {r['steps']} tokens {r['tokens']} -> {'PASS' if r['pass'] else 'FAIL'}")
    passed = sum(r["pass"] for _, r in results)
    print(f"passed {passed}/{len(results)}, mean steps {sum(r['steps'] for _, r in results) / len(results):.2f}, "
          f"total tokens {sum(r['tokens'] for _, r in results)}")
