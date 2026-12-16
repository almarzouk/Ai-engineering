from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict

class RoutingDecision(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    category: Literal["invoice", "policy", "unknown"]
    evidence_id: Optional[str]

def validate_response(raw: str, available: set[str]) -> RoutingDecision:
    result = RoutingDecision.model_validate_json(raw)
    if result.category == "unknown":
        if result.evidence_id is not None:
            raise ValueError("Unknown classifications may not claim evidence")
    elif result.evidence_id not in available:
        raise ValueError("Evidence is not present in the request")
    return result

if __name__ == "__main__":
    decision = validate_response('{"category":"invoice","evidence_id":"P-1"}', {"P-1"})
    assert validate_response('{"category":"unknown","evidence_id":null}', set()).evidence_id is None
    try:
        validate_response('{"category":"invoice","evidence_id":"P-3"}', {"P-1"})
    except ValueError:
        pass
    else:
        raise AssertionError("Ungrounded evidence accepted")
    print(decision.category, decision.evidence_id)
