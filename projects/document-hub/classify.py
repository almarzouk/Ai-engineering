"""Simulate the provider contract for document routing."""
from argparse import ArgumentParser
import json
from pathlib import Path
from typing import Protocol

import httpx

CATEGORIES = {"invoice", "policy", "unknown"}
MAX_DOCUMENT_BYTES = 16_384


class Provider(Protocol):
    def classify(self, text: str) -> object:
        ...


class HttpProvider:
    """Transport for the hub's /classify provider contract."""

    def __init__(self, client: httpx.Client):
        self.client = client

    def classify(self, text: str) -> object:
        response = self.client.post("/classify", json={"text": text})
        response.raise_for_status()
        return response.json()


def classify_document(path: Path, provider: Provider) -> dict:
    with path.open("rb") as source:
        content = source.read(MAX_DOCUMENT_BYTES + 1)
    if len(content) > MAX_DOCUMENT_BYTES:
        raise ValueError("Document exceeds local classification input limit")
    text = content.decode("utf-8").strip()
    if not text:
        raise ValueError("Document must contain text")
    raw = provider.classify(text)
    category = raw.get("category") if isinstance(raw, dict) else None
    if not isinstance(category, str) or category not in CATEGORIES:
        raise ValueError("Provider returned an unsupported category")
    return {"document": path.name, "category": category, "requires_review": category == "unknown"}


def synthetic_provider(request: httpx.Request) -> httpx.Response:
    text = json.loads(request.content)["text"].casefold()
    if "invoice" in text:
        category = "invoice"
    elif "returns" in text:
        category = "policy"
    else:
        category = "unknown"
    return httpx.Response(200, json={"category": category})


def main():
    parser = ArgumentParser()
    parser.add_argument("source", type=Path)
    request = parser.parse_args()
    with httpx.Client(
        base_url="https://provider.test", transport=httpx.MockTransport(synthetic_provider),
        timeout=httpx.Timeout(2.0, connect=0.5),
    ) as client:
        try:
            print(json.dumps(classify_document(request.source, HttpProvider(client))))
        except (ValueError, OSError, httpx.HTTPError) as error:
            parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
