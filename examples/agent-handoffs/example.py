MAX_HANDOFFS = 3
AGENTS = {  # each specialist has its own instructions and its own tool allow-list
    "triage": {"instructions": "Route the ticket. Never answer it.", "tools": [], "may_hand_to": ["billing", "shipping"]},
    "billing": {"instructions": "Answer invoice questions.", "tools": ["invoice_status"], "may_hand_to": ["shipping"]},
    "shipping": {"instructions": "Answer parcel questions.", "tools": ["track_parcel"], "may_hand_to": ["billing"]},
}
TICKETS = {"T-1": "I was charged twice for invoice I-9", "T-2": "Where is my parcel P-3?",
           "T-3": "A parcel arrived broken and I want the money back"}
SCRIPT = {  # recorded decisions of the model, keyed by (ticket, agent)
    ("T-1", "triage"): {"handoff": "billing", "summary": {"issue": "double charge", "refs": ["I-9"]}},
    ("T-1", "billing"): {"tool": "invoice_status", "answer": "Invoice I-9 was charged twice, refund queued."},
    ("T-2", "triage"): {"handoff": "shipping", "summary": {"issue": "parcel location", "refs": ["P-3"]}},
    ("T-2", "shipping"): {"tool": "track_parcel", "answer": "Parcel P-3 is at the local depot."},
    ("T-3", "triage"): {"handoff": "billing", "summary": {"issue": "broken parcel refund", "refs": []}},
    ("T-3", "billing"): {"handoff": "shipping", "summary": {"issue": "broken parcel refund", "refs": []}},
    ("T-3", "shipping"): {"handoff": "billing", "summary": {"issue": "broken parcel refund", "refs": []}},
}


def run(ticket_id: str) -> tuple:
    agent, handoffs, route, context = "triage", 0, ["triage"], {"ticket_id": ticket_id, "text": TICKETS[ticket_id]}
    while True:
        spec = AGENTS[agent]
        print(f"  {agent}: tools={spec['tools']} context={sorted(context)}")
        decision = SCRIPT[ticket_id, agent]
        if "handoff" in decision:
            target = decision["handoff"]
            if target not in spec["may_hand_to"]:
                raise PermissionError(f"{agent} may not hand off to {target}")
            if handoffs == MAX_HANDOFFS:
                return route, "escalated to a person: handoff limit"
            handoffs += 1
            agent, context = target, {"ticket_id": ticket_id, **decision["summary"]}  # a summary, not the history
            route.append(agent)
            continue
        if decision["tool"] not in spec["tools"]:
            raise PermissionError(f"{agent} may not use {decision['tool']}")
        return route, decision["answer"]


if __name__ == "__main__":
    for ticket_id in TICKETS:
        print(ticket_id, TICKETS[ticket_id])
        route, result = run(ticket_id)
        print("  route:", " -> ".join(route), "|", result)
