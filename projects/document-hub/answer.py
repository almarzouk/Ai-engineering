"""Return a cited extract or an explicit abstention from the PostgreSQL index."""
from argparse import ArgumentParser
import json
from math import isfinite
import os

import psycopg

from search import HashEncoder
from vector_store import BASELINE_VERSION, nearest


def answer(connection, tenant: str, question: str, *, maximum_distance: float = 0.6) -> dict:
    if not isfinite(maximum_distance) or not 0 <= maximum_distance <= 2:
        raise ValueError("Invalid distance limit")
    vector, = HashEncoder().encode([question])
    hits = nearest(connection, tenant, BASELINE_VERSION, vector, k=1)
    if not hits or not 0 <= hits[0]["distance"] <= maximum_distance:
        return {"status": "insufficient_evidence"}
    hit = hits[0]
    return {
        "status": "answered",
        "quote": hit["text"],
        "citation": {"file": hit["file"], "page": hit["page"], "chunk_id": hit["chunk_id"]},
    }


def main():
    parser = ArgumentParser()
    parser.add_argument("tenant")
    parser.add_argument("question")
    args = parser.parse_args()
    dsn = os.environ.get("ACADEMY_PGVECTOR_DSN")
    if not dsn:
        parser.exit(2, "Set ACADEMY_PGVECTOR_DSN to an isolated lab database\n")
    try:
        with psycopg.connect(dsn) as connection:
            result = answer(connection, args.tenant, args.question)
    except (ValueError, psycopg.Error) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
