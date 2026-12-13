"""Run a reproducible retrieval comparison in a dedicated temporary PostgreSQL table."""
from argparse import ArgumentParser
from collections import defaultdict
import json
import os
from pathlib import Path

import psycopg

from hybrid import hybrid, lexical
from search import HashEncoder
from vector_store import BASELINE_VERSION, nearest, vector_parameter

DATA = Path(__file__).resolve().parents[2] / "datasets" / "retrieval" / "office.json"


def prepare(connection, passages: list[dict], *, tenant: str = "evaluation") -> None:
    connection.execute("""
        CREATE TEMP TABLE IF NOT EXISTS hub_vectors (
            tenant text, model_version text, chunk_id text, source_file text,
            page integer, passage text, embedding vector(512)
        )
    """)
    connection.execute("DELETE FROM pg_temp.hub_vectors WHERE tenant = %s", (tenant,))
    vectors = HashEncoder().encode([item["text"] for item in passages])
    with connection.cursor() as cursor:
        cursor.executemany(
            "INSERT INTO hub_vectors VALUES (%s, %s, %s, %s, %s, %s, %s::vector)",
            [
                (tenant, BASELINE_VERSION, item["id"], item.get("file", "synthetic.txt"), item["page"],
                 item["text"], vector_parameter(vector))
                for item, vector in zip(passages, vectors)
            ],
        )


def evaluate(connection, fixture: dict, *, k: int) -> dict:
    if not 1 <= k <= 10 or not fixture["questions"]:
        raise ValueError("Expected questions and a result limit of 1–10")
    prepare(connection, fixture["passages"])
    summary = defaultdict(list)
    for case in fixture["questions"]:
        query = case["question"]
        refs = set(case["references"])
        if not refs:
            raise ValueError("Retrieval evaluation requires a reference")
        vector, = HashEncoder().encode([query])
        for method, hits in [
            ("lexical", lexical(connection, "evaluation", query, k=k)),
            ("vector", nearest(connection, "evaluation", BASELINE_VERSION, vector, k=k)),
            ("hybrid", hybrid(connection, "evaluation", query, k=k)),
        ]:
            matched = refs.intersection(item["chunk_id"] for item in hits)
            summary[method].append((bool(matched), len(matched) / len(refs)))
    count = len(fixture["questions"])
    return {
        method: {
            "questions": count,
            "k": k,
            "hit_rate": sum(hit for hit, _ in scores) / count,
            "recall": sum(recall for _, recall in scores) / count,
        }
        for method, scores in summary.items()
    }


def main():
    parser = ArgumentParser()
    parser.add_argument("--k", type=int, default=2)
    args = parser.parse_args()
    dsn = os.environ.get("ACADEMY_PGVECTOR_DSN")
    if not dsn:
        parser.exit(2, "Set ACADEMY_PGVECTOR_DSN to an isolated lab database\n")
    try:
        fixture = json.loads(DATA.read_text(encoding="utf-8"))
        with psycopg.connect(dsn) as connection:
            summary = evaluate(connection, fixture, k=args.k)
    except (ValueError, OSError, psycopg.Error) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
