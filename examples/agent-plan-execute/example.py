import json
import re

MAX_STEPS = 4
PLANS = [  # recorded model replies: the first plan forgets I-3
    '[{"tool": "mark_paid", "args": {"invoice_id": "I-1"}}, {"tool": "send_reminder", "args": {"invoice_id": "I-2"}}]',
    '[{"tool": "mark_paid", "args": {"invoice_id": "I-3"}}]',
]


def new_state() -> dict:
    return {"invoices": {"I-1": {"confirmed": True, "paid": False, "overdue": False, "reminded": False},
                         "I-2": {"confirmed": False, "paid": False, "overdue": True, "reminded": False},
                         "I-3": {"confirmed": True, "paid": False, "overdue": False, "reminded": False}}}


TOOLS = {
    "mark_paid": lambda state, invoice_id: state["invoices"][invoice_id].update(paid=True),
    "send_reminder": lambda state, invoice_id: state["invoices"][invoice_id].update(reminded=True),
}


def validate_plan(raw: str) -> list:
    plan = json.loads(raw)
    if not isinstance(plan, list) or not 1 <= len(plan) <= MAX_STEPS:
        raise ValueError(f"Plan must have 1 to {MAX_STEPS} steps")
    for step in plan:
        if step.get("tool") not in TOOLS:
            raise ValueError("Tool not allowed: " + str(step.get("tool")))
        args = step.get("args", {})
        if set(args) != {"invoice_id"} or not re.fullmatch(r"I-\d+", str(args["invoice_id"])):
            raise ValueError("Bad arguments for " + step["tool"])
    return plan


def verify(state: dict) -> list:
    problems = []
    for name, invoice in sorted(state["invoices"].items()):
        if invoice["confirmed"] and not invoice["paid"]:
            problems.append(f"{name} is confirmed but not paid")
        if invoice["overdue"] and not invoice["reminded"]:
            problems.append(f"{name} is overdue but not reminded")
    return problems


def scripted_planner(feedback: list) -> str:  # a real planner would send the feedback to the model
    return PLANS[1 if feedback else 0]


def run(state: dict, planner) -> str:
    feedback = []
    for attempt in (1, 2):  # the first plan and at most one re-plan
        plan = validate_plan(planner(feedback))  # nothing runs before this passes
        for step in plan:
            TOOLS[step["tool"]](state, **step["args"])
        feedback = verify(state)
        print(f"plan {attempt}: {len(plan)} steps, problems: {feedback or 'none'}")
        if not feedback:
            return "verified"
    return "failed after re-plan"


if __name__ == "__main__":
    print(run(new_state(), scripted_planner))
    try:
        validate_plan('[{"tool": "delete_invoice", "args": {"invoice_id": "I-1"}}]')
    except ValueError as error:
        print("rejected before running:", error)
