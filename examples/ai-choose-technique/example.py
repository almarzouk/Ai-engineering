from dataclasses import dataclass


@dataclass
class Requirements:
    missing_knowledge: bool = False   # needs private or fresh data the model never saw
    needs_action: bool = False        # must read live data, change something, or compute exactly
    behaviour_gap: bool = False       # style, format or cost at scale still wrong after good prompting
    labelled_examples: int = 0        # how many reviewed input/output pairs exist


def choose(req: Requirements) -> list:
    """Escalate from the cheapest technique. Each step is added only for a stated reason."""
    plan = ["prompt: clear instructions and examples"]
    if req.missing_knowledge:
        plan.append("retrieval: put the relevant documents in the prompt")
    if req.needs_action:
        plan.append("tools: let the model call your code and APIs")
    if req.behaviour_gap:
        if req.labelled_examples >= 500:  # example threshold, not a rule
            plan.append("fine-tune: train on labelled examples, then compare with evals")
        else:
            plan.append("collect labelled examples before any fine-tuning")
    return plan


SCENARIOS = {
    "FAQ over company documents": Requirements(missing_knowledge=True),
    "Order status for a customer": Requirements(needs_action=True),
    "Tone tagging, 1M messages a day": Requirements(behaviour_gap=True, labelled_examples=20000),
    "Summarise a pasted email": Requirements(),
}

if __name__ == "__main__":
    for name, requirements in SCENARIOS.items():
        print(name)
        for step in choose(requirements):
            print("  -", step)
