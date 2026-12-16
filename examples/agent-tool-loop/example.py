def run(planner, tool, *, limit: int) -> dict:
    if limit < 1:
        raise ValueError("Expected a positive step limit")
    observations = []
    for _ in range(limit):
        action = planner(tuple(observations))
        if action is None:
            return {"status": "done", "observations": observations}
        observations.append(tool(action))
    return {"status": "step_limit", "observations": observations}

if __name__ == "__main__":
    def read(event):
        return f"{event}: pending_review"

    assert run(lambda items: None if items else "E-1", read, limit=2)["status"] == "done"
    result = run(lambda items: "E-1", read, limit=2)
    assert result["observations"] == ["E-1: pending_review"] * 2
    print(result["status"], len(result["observations"]))
