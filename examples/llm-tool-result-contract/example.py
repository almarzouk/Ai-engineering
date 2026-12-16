from typing import Literal

from pydantic import BaseModel, ConfigDict

class ToolResult(BaseModel):
    model_config = ConfigDict(strict=True)
    order_id: str
    status: Literal["ready", "pending", "unavailable"]

def public_result(order_id: str, raw: dict) -> str:
    result = ToolResult.model_validate({
        "order_id": raw.get("order_id"), "status": raw.get("status"),
    })
    if result.order_id != order_id:
        raise ValueError("Unexpected order identifier")
    return result.model_dump_json()

if __name__ == "__main__":
    value = public_result("A", {"order_id": "A", "status": "ready", "internal_notes": "private"})
    assert "private" not in value
    try:
        public_result("A", {"order_id": "B", "status": "ready"})
    except ValueError:
        pass
    else:
        raise AssertionError("Unexpected order accepted")
    print(value)
