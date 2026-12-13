"""Read invoice job status through a bounded, tool-only assistant."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sqlite3

from pydantic import BaseModel, ConfigDict, Field

from workflow import inspect


class EventLookup(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    event_id: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,64}$")


def lookup_status(database: Path, tenant: str, raw: str) -> dict:
    lookup = EventLookup.model_validate_json(raw)
    job = inspect(database, tenant, lookup.event_id)
    if job is None:
        return {"event_id": lookup.event_id, "status": "unavailable"}
    return {
        "event_id": lookup.event_id,
        "status": job["status"],
        "requires_review": job["status"] == "pending_review",
    }


def run_agent(database: Path, tenant: str, planner, *, max_steps: int = 3) -> dict:
    if not 1 <= max_steps <= 10:
        raise ValueError("Step budget must be between 1 and 10")
    observations = []
    for _ in range(max_steps):
        action = planner(tuple(dict(item) for item in observations))
        if action is None:
            return {"status": "done", "observations": observations}
        name, raw = action
        if name != "lookup_status":
            return {"status": "tool_denied", "observations": observations}
        try:
            observation = lookup_status(database, tenant, raw)
        except ValueError:
            return {"status": "invalid_tool_input", "observations": observations}
        observations.append(observation)
    return {"status": "step_limit", "observations": observations}


def local_planner(request: str, event_id: str):
    def plan(observations):
        if observations:
            return None
        name = "lookup_status" if request == "status" else "approve_invoice"
        return name, json.dumps({"event_id": event_id})
    return plan


def main():
    parser = ArgumentParser()
    parser.add_argument("database", type=Path)
    parser.add_argument("tenant")
    parser.add_argument("request", choices=("status", "approve"))
    parser.add_argument("event_id")
    args = parser.parse_args()
    try:
        # CLI scope is supplied by the local operator; a service must derive it from a verified session.
        result = run_agent(args.database, args.tenant, local_planner(args.request, args.event_id))
    except (OSError, sqlite3.Error) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
