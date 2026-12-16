"""Exact vector search over PDF chunks with interchangeable local encoders."""
from argparse import ArgumentParser
from dataclasses import dataclass
import hashlib
import json
from math import hypot, isfinite
from pathlib import Path
import re
from typing import Protocol

import httpx
from pypdf.errors import PdfReadError

from pdf_index import page_manifest

Vector = tuple[float, ...]


class Encoder(Protocol):
    def encode(self, texts: list[str]) -> list[Vector]:
        ...


class HashEncoder:
    """Offline lexical vector baseline with stable, signed hashing."""

    def encode(self, texts: list[str]) -> list[Vector]:
        vectors = []
        for text in texts:
            components = [0.0] * 512
            for token in re.findall(r"[^\W_]+", text.casefold()):
                digest = hashlib.blake2b(token.encode("utf-8"), digest_size=4).digest()
                bucket = int.from_bytes(digest[:2], "big") % len(components)
                components[bucket] += -1 if digest[2] & 1 else 1
            vectors.append(tuple(components))
        return vectors


class OllamaEncoder:
    def __init__(self, client: httpx.Client, model: str):
        self.client = client
        self.model = model

    def encode(self, texts: list[str]) -> list[Vector]:
        if not texts:
            return []
        response = self.client.post("/api/embed", json={
            "model": self.model, "input": texts, "truncate": False,
        })
        response.raise_for_status()
        result = response.json()
        vectors = result.get("embeddings") if isinstance(result, dict) else None
        if not isinstance(vectors, list) or len(vectors) != len(texts):
            raise ValueError("Unexpected embedding batch size")
        if any(not isinstance(vector, list) for vector in vectors):
            raise ValueError("Invalid embedding vector")
        return [tuple(vector) for vector in vectors]


def normalized(vector: Vector) -> Vector:
    if not vector or any(type(value) not in (int, float) or not isfinite(value) for value in vector):
        raise ValueError("Expected finite numeric embedding values")
    length = hypot(*vector)
    if not length or not isfinite(length):
        raise ValueError("Expected finite, non-zero vector length")
    return tuple(value / length for value in vector)


@dataclass(frozen=True)
class Entry:
    source: str
    chunk_id: str
    page: int
    text: str
    vector: Vector


class TenantSearch:
    def __init__(self, encoder: Encoder):
        self.encoder = encoder
        self.entries: dict[str, dict[str, Entry]] = {}
        self.dimension = 0

    def add_pdf(self, tenant: str, source: Path) -> int:
        manifest = page_manifest(source)
        chunks = manifest["chunks"]
        vectors = self.encoder.encode([chunk["text"] for chunk in chunks])
        if len(vectors) != len(chunks):
            raise ValueError("Unexpected embedding batch size")
        entries = [
            Entry(source.name, chunk["id"], chunk["page"], chunk["text"], normalized(vector))
            for chunk, vector in zip(chunks, vectors)
        ]
        if entries:
            dimension = self.dimension or len(entries[0].vector)
            if any(len(entry.vector) != dimension for entry in entries):
                raise ValueError("Embedding dimensions differ")
            self.dimension = dimension
            self.entries.setdefault(tenant, {}).update((entry.chunk_id, entry) for entry in entries)
        return len(entries)

    def query(self, tenant: str, text: str, *, k: int = 3) -> list[dict]:
        if not 1 <= k <= 50 or not any(char.isalnum() for char in text):
            raise ValueError("Expected a query and a result limit between 1 and 50")
        entries = self.entries.get(tenant)
        if not entries:
            return []
        vectors = self.encoder.encode([text])
        if len(vectors) != 1 or len(vectors[0]) != self.dimension:
            raise ValueError("Query embedding dimension differs")
        query = normalized(vectors[0])
        ranked = sorted(
            ((sum(a * b for a, b in zip(query, entry.vector)), entry) for entry in entries.values()),
            key=lambda hit: (-hit[0], hit[1].chunk_id),
        )
        return [
            {"score": round(score, 6), "file": entry.source, "chunk_id": entry.chunk_id,
             "page": entry.page, "text": entry.text}
            for score, entry in ranked[:k]
        ]


def search(source: Path, query: str, encoder: Encoder) -> list[dict]:
    index = TenantSearch(encoder)
    index.add_pdf("local", source)
    return index.query("local", query)


def main():
    parser = ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("query")
    parser.add_argument("--ollama-model", help="Use a locally installed Ollama embedding model")
    args = parser.parse_args()
    try:
        if args.ollama_model:
            with httpx.Client(base_url="http://127.0.0.1:11434", timeout=30.0) as client:
                results = search(args.source, args.query, OllamaEncoder(client, args.ollama_model))
        else:
            results = search(args.source, args.query, HashEncoder())
    except (OSError, ValueError, PdfReadError, httpx.HTTPError) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
