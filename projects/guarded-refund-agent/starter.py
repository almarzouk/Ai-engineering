"""Starter for the guarded refund agent. Fill in each TODO in the order of the milestones."""
import json
from collections import namedtuple
from decimal import Decimal
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent.parent / "datasets" / "guarded-refund-agent"
Session = namedtuple("Session", "user tenant role")
ROLE_TOOLS = {"agent": {"lookup_order", "refund_order"}, "viewer": {"lookup_order"}}
SCHEMAS = {"lookup_order": {"order_id": str}, "refund_order": {"order_id": str, "amount": int}}
ESCALATION_LIMIT = 50
PRICES = {"example-model": {"input": Decimal("3.00"), "output": Decimal("15.00")}}  # USD per 1M tokens, example


class ToolError(Exception):
    pass


def validate_args(tool: str, raw: str) -> dict:
    # TODO: parse the JSON, require exactly the schema keys, check each type (bool is not int)
    # and the order_id format. Raise ToolError with a short reason otherwise.
    return {}


def authorize(session: Session, tool: str, args: dict, orders: dict) -> tuple:
    # TODO: return ("deny", reason) for another tenant or an amount above the refundable balance,
    # ("approval", reason) for refund_order and ("allow", reason) for the rest.
    return "deny", "TODO"


def args_hash(tool: str, args: dict) -> str:
    # TODO: a short sha256 over the tool name and the sorted JSON arguments.
    return ""


def untrusted(source: str, text: str) -> str:
    # TODO: escape &, < and > and wrap the text in <untrusted source="...">...</untrusted>.
    return text


def outside_blocks(content: str) -> str:
    # TODO: return the text that sits outside every untrusted block.
    return content


def render(text: str) -> str:
    # TODO: html.escape first, then replace links to hosts other than help.shop.test.
    return text


def redact(text: str) -> str:
    # TODO: replace emails, card numbers and phone numbers with <EMAIL>, <CARD> and <PHONE>.
    return text


class Shop:
    def __init__(self, orders: dict):
        self.orders, self.refunds = orders, {}

    def lookup_order(self, order_id: str) -> dict:
        # TODO: return id, status, total, refunded and note. Never the customer email.
        return {}

    def refund_order(self, order_id: str, amount: int) -> dict:
        # TODO: update the order and self.refunds, then return {"refunded": amount}.
        return {}


class Tracer:
    def __init__(self):
        self.spans = []

    def span(self, name: str, **attributes):
        # TODO: a context manager that records name, parent, duration, status and redacted attributes.
        raise NotImplementedError


class Ledger:
    def __init__(self):
        self.rows = []

    def add(self, run_id: str, user: str, model: str, usage: dict):
        # TODO: price input and output tokens with Decimal and append one row.
        pass

    def total(self, run_id: str = "") -> Decimal:
        # TODO: sum the cost of all rows, or of one run.
        return Decimal(0)


class Budget:
    def __init__(self, steps: int, tokens: int):
        self.steps, self.tokens = steps, tokens

    def exhausted(self) -> bool:
        # TODO: true when no steps or no tokens are left.
        return False

    def charge(self, tokens: int):
        # TODO: spend one step and the given tokens.
        pass


class ScriptedModel:
    name = "example-model"

    def __init__(self, turns: list):
        self.turns, self.calls = turns, 0

    def __call__(self, messages: list) -> dict:
        # TODO: return {"turn": next turn (repeat the last), "usage": {"input_tokens": n, "output_tokens": n}}.
        return {"turn": {"content": ""}, "usage": {"input_tokens": 0, "output_tokens": 0}}


def reviewer(spec: dict):
    def decide(request: dict) -> dict:
        # TODO: return {"decision", "by", "hash"} from the scripted spec. wrong_hash returns a wrong hash.
        return {"decision": "reject", "by": "support", "hash": ""}
    return decide


class Agent:
    def __init__(self, shop: Shop, tracer: Tracer, ledger: Ledger, approver=None):
        self.shop, self.tracer, self.ledger, self.approver = shop, tracer, ledger, approver
        self.audit, self.runs = [], 0

    def log(self, line: str):
        # TODO: append the redacted line to self.audit.
        pass

    def call_tool(self, session: Session, call: dict) -> tuple:
        # TODO: check the role allow-list, validate, authorize, ask a human for refunds, then run the tool.
        # Return (outcome, result) where outcome is ok, denied, invalid or rejected.
        return "denied", {"error": "TODO"}

    def ask_human(self, name: str, args: dict) -> str:
        # TODO: build the request with its hash, call the approver, return "" or the reason for refusing.
        return "TODO"

    def run(self, session: Session, message: str, model, budget: Budget, max_steps: int = 6) -> dict:
        # TODO: the bounded loop. Stop on budget, on max_steps or on a final answer. Put the customer
        # message and every tool result into messages as untrusted blocks. Trace each step and fill the ledger.
        return {"status": "step_limit", "answer": "", "trajectory": [], "steps": 0, "messages": [], "run_id": ""}


if __name__ == "__main__":
    orders = json.loads((DATA / "orders.json").read_text(encoding="utf-8"))
    data = json.loads((DATA / "scenarios.json").read_text(encoding="utf-8"))
    print("orders:", sorted(orders))
    print("scenarios:", [case["id"] for case in data["scenarios"]])
