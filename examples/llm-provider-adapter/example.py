from dataclasses import dataclass


@dataclass(frozen=True)
class ChatResult:
    provider: str
    text: str
    complete: bool
    input_tokens: int
    output_tokens: int


class ProviderError(Exception):
    def __init__(self, status: int):
        super().__init__(f"HTTP {status}")
        self.status = status


def from_chat_completions(name: str, raw: dict) -> ChatResult:
    choice = raw["choices"][0]
    usage = raw["usage"]
    return ChatResult(name, choice["message"]["content"] or "", choice["finish_reason"] == "stop",
                      usage["prompt_tokens"], usage["completion_tokens"])


def from_messages(name: str, raw: dict) -> ChatResult:
    text = "".join(block["text"] for block in raw["content"] if block["type"] == "text")
    usage = raw["usage"]
    return ChatResult(name, text, raw["stop_reason"] == "end_turn", usage["input_tokens"], usage["output_tokens"])


class ScriptedProvider:
    """A fake provider: each call takes the next scripted item, a raw response or an error."""

    def __init__(self, name: str, adapter, script: list):
        self.name, self.adapter, self.script = name, adapter, list(script)

    def complete(self, system: str, user: str) -> ChatResult:
        item = self.script.pop(0)
        if isinstance(item, Exception):
            raise item
        return self.adapter(self.name, item)


def worth_failover(error: Exception) -> bool:
    if isinstance(error, TimeoutError):
        return True
    return isinstance(error, ProviderError) and (error.status == 429 or error.status >= 500)


def complete_with_failover(providers: list, system: str, user: str):
    attempts = []
    for provider in providers:
        try:
            result = provider.complete(system, user)
        except Exception as error:
            attempts.append(f"{provider.name}:{type(error).__name__}({error})")
            if not worth_failover(error):
                return None, attempts
            continue
        attempts.append(f"{provider.name}:ok")
        return result, attempts
    return None, attempts


CHAT = {"choices": [{"message": {"content": "Replace the cracked screen."}, "finish_reason": "stop"}],
        "usage": {"prompt_tokens": 40, "completion_tokens": 6}}
MESSAGES = {"content": [{"type": "text", "text": "Send a replacement for the cracked screen."}],
            "stop_reason": "end_turn", "usage": {"input_tokens": 44, "output_tokens": 9}}
SCENARIOS = {
    "primary ok": ([CHAT], [MESSAGES]),
    "primary 503": ([ProviderError(503)], [MESSAGES]),
    "primary timeout": ([TimeoutError("read timed out")], [MESSAGES]),
    "primary 400": ([ProviderError(400)], [MESSAGES]),
    "both 429": ([ProviderError(429)], [ProviderError(429)]),
}

if __name__ == "__main__":
    for scenario, (first, second) in SCENARIOS.items():
        providers = [ScriptedProvider("primary", from_chat_completions, first),
                     ScriptedProvider("secondary", from_messages, second)]
        result, attempts = complete_with_failover(providers, "Summarize the ticket.", "Order 5521: cracked screen.")
        served = f"{result.provider} -> {result.text!r}" if result else "no result"
        print(f"{scenario:<16} {served}\n{'':<16} attempts: {' | '.join(attempts)}")
