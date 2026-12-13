from typing import Optional

def add_rejection(message: str, previous: Optional[list[str]] = None) -> list[str]:
    result = [] if previous is None else list(previous)
    result.append(message)
    return result

assert add_rejection("line 2") == ["line 2"]
assert add_rejection("line 3") == ["line 3"]
initial = ["line 1"]
assert add_rejection("line 4", initial) == ["line 1", "line 4"]
assert initial == ["line 1"]
print(add_rejection("line 4"))
