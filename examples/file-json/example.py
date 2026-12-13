import json
from pathlib import Path
from tempfile import TemporaryDirectory

def currency_from(path: Path) -> str:
    with path.open(encoding="utf-8") as source:
        payload = json.load(source)
    if not isinstance(payload, dict) or payload.get("currency") not in ("EUR", "USD"):
        raise ValueError("Unsupported currency")
    return payload["currency"]

with TemporaryDirectory() as directory:
    path = Path(directory) / "settings.json"
    path.write_text('{"currency":"EUR"}', encoding="utf-8")
    print(currency_from(path))
