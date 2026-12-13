from pydantic import BaseModel, ConfigDict, Field

class Lookup(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    event_id: str = Field(pattern=r"^[A-Z]-[0-9]{1,6}$")

def invoke(tool: str, arguments: str, tenant: str, records: dict) -> str:
    if tool != "lookup_status":
        raise ValueError("Tool is not available")
    request = Lookup.model_validate_json(arguments)
    return records.get((tenant, request.event_id), "unavailable")

if __name__ == "__main__":
    records = {("office", "E-1"): "pending_review", ("other", "E-1"): "approved"}
    assert invoke("lookup_status", '{"event_id":"E-1"}', "office", records) == "pending_review"
    try:
        invoke("lookup_status", '{"event_id":"E-1","tenant":"other"}', "office", records)
    except ValueError:
        pass
    else:
        raise AssertionError("Unexpected tenant supplied by the tool request")
    print(invoke("lookup_status", '{"event_id":"E-1"}', "office", records))
