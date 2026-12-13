"""Bounded Responses tool loop for the local support lab."""
import json

import httpx

ORDER_TOOL = {
    "type": "function",
    "name": "order_status",
    "description": "Read the status of an order in the current account.",
    "strict": True,
    "parameters": {
        "type": "object",
        "properties": {"order_id": {"type": "string"}},
        "required": ["order_id"],
        "additionalProperties": False,
    },
}
PROMPT = "Use order_status to answer order status requests. Never invent an order status."


class ProviderUnavailable(RuntimeError):
    pass


def completed_event(response: httpx.Response) -> bool:
    data = []
    for line in response.iter_lines():
        if line.startswith("data:"):
            data.append(line[5:].removeprefix(" "))
        elif not line and data:
            event = json.loads("\n".join(data))
            data.clear()
            if event["type"] == "response.completed":
                return event["response"]["status"] == "completed"
            if event["type"] in {"response.failed", "response.incomplete", "error"}:
                return False
    return False


class ResponsesProvider:
    def __init__(self, client: httpx.Client, model: str):
        self.client = client
        self.model = model

    def answer(self, question, dispatch, abstain):
        messages = [{"role": "user", "content": question}]
        request = {
            "model": self.model, "instructions": PROMPT, "store": False,
            "max_output_tokens": 512, "input": messages,
        }
        try:
            proposed = self.client.post("responses", json={
                **request, "tools": [ORDER_TOOL], "parallel_tool_calls": False,
            })
            proposed.raise_for_status()
            raw = proposed.json()
            if raw["status"] != "completed":
                raise ProviderUnavailable("Initial response did not complete")
            calls = [item for item in raw["output"] if item["type"] == "function_call"]
            if len(calls) != 1 or calls[0]["name"] != "order_status":
                return abstain
            call = calls[0]
            call_id = call.get("call_id")
            if not isinstance(call_id, str) or not call_id:
                raise ProviderUnavailable("Missing function call identifier")
            result = dispatch(("order_status", json.loads(call["arguments"])))
            outputs = [*messages, *raw["output"], {
                "type": "function_call_output", "call_id": call_id,
                "output": result.model_dump_json(exclude_none=True),
            }]
            with self.client.stream("POST", "responses", json={
                **request, "input": outputs, "stream": True,
            }) as stream:
                stream.raise_for_status()
                if not completed_event(stream):
                    raise ProviderUnavailable("Tool continuation did not complete")
            # Public status comes from the validated tool, not from free-form model text.
            return result
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as error:
            raise ProviderUnavailable("Model provider unavailable") from error
