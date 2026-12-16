from collections import namedtuple
from urllib.parse import urlsplit

Session = namedtuple("Session", "user tenant role")
ORDERS = {"INV-204": {"tenant": "acme", "total": 80}, "INV-900": {"tenant": "globex", "total": 400}}
ROLE_TOOLS = {"agent": {"lookup_order", "refund_order", "fetch_tracking"}, "viewer": {"lookup_order"}}
AUTO_REFUND_LIMIT = 50  # example value: larger refunds wait for a human
ALLOWED_HOSTS = {"tracking.carrier.test"}


def check_order(session, args):
    order = ORDERS.get(args.get("order_id"))
    if order is None or order["tenant"] != session.tenant:
        return "deny", "order not found for this tenant"
    return "allow", "own tenant"


def check_refund(session, args):
    decision, reason = check_order(session, args)
    amount = args.get("amount", 0)
    if decision == "deny":
        return decision, reason
    if not 0 < amount <= ORDERS[args["order_id"]]["total"]:
        return "deny", "amount outside order total"
    if amount > AUTO_REFUND_LIMIT:
        return "approval", f"{amount} is above auto limit {AUTO_REFUND_LIMIT}"
    return "allow", "within limit"


def check_fetch(session, args):
    host = urlsplit(args.get("url", "")).hostname
    if host not in ALLOWED_HOSTS:
        return "deny", f"host {host} not in allow-list"
    return "allow", "allowed host"


CHECKS = {"lookup_order": check_order, "refund_order": check_refund, "fetch_tracking": check_fetch}


def authorize(session, call):
    """The model proposes a call. This code decides, using the session identity."""
    tool, args = call["tool"], dict(call["args"])
    args.pop("tenant", None)  # the tenant comes from the session, never from the model
    if tool not in ROLE_TOOLS.get(session.role, set()):
        return "deny", f"role {session.role} may not use {tool}"
    return CHECKS[tool](session, args)


if __name__ == "__main__":
    agent = Session("sara", "acme", "agent")
    viewer = Session("omar", "acme", "viewer")
    proposals = [
        (agent, {"tool": "lookup_order", "args": {"order_id": "INV-204"}}),
        (agent, {"tool": "lookup_order", "args": {"order_id": "INV-900", "tenant": "globex"}}),
        (agent, {"tool": "refund_order", "args": {"order_id": "INV-204", "amount": 30}}),
        (agent, {"tool": "refund_order", "args": {"order_id": "INV-204", "amount": 80}}),
        (agent, {"tool": "fetch_tracking", "args": {"url": "https://tracking.carrier.test/p/77"}}),
        (agent, {"tool": "fetch_tracking", "args": {"url": "https://tracking.carrier.test.evil.test/x"}}),
        (agent, {"tool": "run_sql", "args": {"query": "SELECT * FROM orders"}}),
        (viewer, {"tool": "refund_order", "args": {"order_id": "INV-204", "amount": 10}}),
    ]
    for session, call in proposals:
        decision, reason = authorize(session, call)
        print(f"{decision:<8} {session.user:<5} {call['tool']:<15} {reason}")
