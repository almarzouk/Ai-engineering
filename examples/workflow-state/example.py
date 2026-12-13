TRANSITIONS = {
    ("received", "extract"): "pending_review",
    ("pending_review", "approve"): "accepted",
    ("pending_review", "reject"): "rejected",
}

def advance(state: str, event: str) -> str:
    try:
        return TRANSITIONS[state, event]
    except KeyError as error:
        raise ValueError("Invalid transition") from error

print(advance(advance("received", "extract"), "approve"))
