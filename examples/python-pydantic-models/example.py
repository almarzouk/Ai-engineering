from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError


class Triage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: Literal["billing", "shipping", "other"]
    confidence: float = Field(ge=0, le=1)
    summary: str = Field(min_length=1, max_length=200)


class StrictTriage(Triage):
    model_config = ConfigDict(extra="forbid", strict=True)


def check(model_class, raw: str) -> str:
    try:
        triage = model_class.model_validate_json(raw)
    except ValidationError as error:
        problems = [".".join(map(str, e["loc"])) + "=" + e["type"] for e in error.errors()]
        return "invalid: " + ", ".join(problems)
    return "ok: %s %s" % (triage.category, triage.confidence)


SAMPLES = [
    '{"category": "billing", "confidence": 0.9, "summary": "Refund request"}',
    '{"category": "billing", "confidence": "high", "summary": "Refund request"}',
    '{"category": "shipping", "confidence": 0.8, "summary": "Late parcel", "note": "hi"}',
]

if __name__ == "__main__":
    for raw in SAMPLES:
        print(check(Triage, raw))
    quoted = '{"category": "other", "confidence": "0.5", "summary": "Thanks"}'
    print("lax:", check(Triage, quoted))
    print("strict:", check(StrictTriage, quoted))
    schema = Triage.model_json_schema()
    print(sorted(schema["properties"]), schema["required"], schema["additionalProperties"])
