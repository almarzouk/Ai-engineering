import os
import sys

import anthropic
from anthropic.types import Message

SYSTEM = "You summarize support tickets for the on-call agent. Reply with one sentence."
TICKET = "Order 5521 arrived with a cracked screen. The customer wants a replacement, not a refund."


def recorded(content: list, stop_reason: str, output_tokens: int) -> dict:
    return {
        "id": "msg_demo", "type": "message", "role": "assistant", "model": "demo-model",
        "content": content, "stop_reason": stop_reason, "stop_sequence": None,
        "usage": {"input_tokens": 41, "output_tokens": output_tokens,
                  "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0},
    }


RECORDED = [
    recorded([{"type": "text", "text": "Order 5521 arrived with a cracked screen and the customer wants a replacement."}], "end_turn", 18),
    recorded([{"type": "text", "text": "Order 5521 arrived with a cracked"}], "max_tokens", 8),
    recorded([], "refusal", 0),
]


def summarize(message: Message) -> str:
    if message.stop_reason == "refusal":
        return "refused: route the ticket to a human"
    if message.stop_reason == "max_tokens":
        return "truncated: do not show a partial summary"
    if message.stop_reason != "end_turn":
        return f"unexpected stop_reason {message.stop_reason}"
    text = "".join(block.text for block in message.content if block.type == "text")
    usage = message.usage
    return f"{text} [{usage.input_tokens} in, {usage.output_tokens} out]"


def call_claude(ticket: str) -> Message:
    client = anthropic.Anthropic()  # credentials: an `ant auth login` profile or ANTHROPIC_API_KEY
    try:
        return client.messages.create(
            model=os.environ["ANTHROPIC_MODEL"],
            max_tokens=16000,
            system=SYSTEM,
            messages=[{"role": "user", "content": ticket}],
        )
    except anthropic.APIStatusError as error:
        sys.exit(f"{type(error).__name__} (HTTP {error.status_code}): {error.message}")
    except anthropic.APIConnectionError as error:
        sys.exit(f"{type(error).__name__}: {error}")
    except TypeError as error:  # raised by the SDK when no credentials resolve
        sys.exit(f"No credentials: run `ant auth login` or set ANTHROPIC_API_KEY. {error}")


if __name__ == "__main__":
    if "--live" in sys.argv:
        messages = [call_claude(TICKET)]
    else:
        messages = [Message.model_validate(data) for data in RECORDED]
    for message in messages:
        print(f"{message.stop_reason}: {summarize(message)}")
