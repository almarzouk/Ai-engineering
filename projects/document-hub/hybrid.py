"""Combine PostgreSQL full-text and pgvector retrieval, then rerank a bounded window."""
from argparse import ArgumentParser
from collections import defaultdict
import json
import os
import re

import psycopg

from search import HashEncoder
from vector_store import BASELINE_VERSION, nearest


def lexical(connection, tenant: str, question: str, *, k: int) -> list[dict]:
    rows = connection.execute(
        """
        WITH query AS (SELECT websearch_to_tsquery('simple', %s) AS term)
        SELECT chunk_id, source_file, page, passage
        FROM hub_vectors CROSS JOIN query
        WHERE tenant = %s AND model_version = %s
          AND to_tsvector('simple', passage) @@ term
        ORDER BY ts_rank_cd(to_tsvector('simple', passage), term) DESC, chunk_id
        LIMIT %s
        """,
        (question, tenant, BASELINE_VERSION, k),
    ).fetchall()
    return [
        {"chunk_id": identifier, "file": filename, "page": page, "text": text}
        for identifier, filename, page, text in rows
    ]


def hybrid(connection, tenant: str, question: str, *, k: int = 3, depth: int = 10) -> list[dict]:
    if not 1 <= k <= depth <= 50:
        raise ValueError("Expected 1 <= k <= depth <= 50")
    if not any(char.isalnum() for char in question):
        raise ValueError("Expected a text query")
    vector, = HashEncoder().encode([question])
    ranks = [
        lexical(connection, tenant, question, k=depth),
        nearest(connection, tenant, BASELINE_VERSION, vector, k=depth),
    ]
    scores = defaultdict(float)
    records = {}
    for ranking in ranks:
        for rank, record in enumerate(ranking, start=1):
            identifier = record["chunk_id"]
            scores[identifier] += 1 / (60 + rank)
            records[identifier] = {key: record[key] for key in ("chunk_id", "file", "page", "text")}
    fused = sorted(records, key=lambda identifier: (-scores[identifier], identifier))[:depth]
    tokens = set(re.findall(r"[^\W_]+", question.casefold()))
    reranked = sorted(fused, key=lambda identifier: -len(
        tokens.intersection(re.findall(r"[^\W_]+", records[identifier]["text"].casefold())),
    ))
    return [records[identifier] for identifier in reranked[:k]]


def main():
    parser = ArgumentParser()
    parser.add_argument("tenant")
    parser.add_argument("question")
    args = parser.parse_args()
    dsn = os.environ.get("ACADEMY_PGVECTOR_DSN")
    if not dsn:
        parser.exit(2, "Set ACADEMY_PGVECTOR_DSN to an isolated lab database\n")
    try:
        # Keep both rankings on the same snapshot if another process indexes documents.
        with psycopg.connect(dsn) as connection:
            connection.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ
            results = hybrid(connection, args.tenant, args.question)
    except (ValueError, psycopg.Error) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
