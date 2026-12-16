from dataclasses import dataclass, field
from typing import Mapping

@dataclass(frozen=True)
class Deployment:
    ready_timeout: int
    provider_key: str = field(repr=False)

def parse_settings(values: Mapping[str, str]) -> Deployment:
    key = values.get("PROVIDER_KEY", "").strip()
    if not key:
        raise ValueError("PROVIDER_KEY is required")
    try:
        timeout = int(values.get("READY_TIMEOUT", "2"))
    except ValueError:
        raise ValueError("READY_TIMEOUT must be an integer") from None
    if not 1 <= timeout <= 5:
        raise ValueError("READY_TIMEOUT must be between 1 and 5")
    return Deployment(timeout, key)

if __name__ == "__main__":
    config = parse_settings({"PROVIDER_KEY": "classroom-only"})
    assert "classroom-only" not in repr(config)
    print(f"ready_timeout={config.ready_timeout}")
