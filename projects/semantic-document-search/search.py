"""Reindex a scoped corpus and compare pgvector search strategies."""
from argparse import ArgumentParser
from collections import defaultdict
import hashlib
import json
from math import hypot, isfinite
import os
from pathlib import Path
import re
from time import perf_counter

import httpx
import psycopg

DIMENSIONS = 384


def tokens(text):
    return re.findall(r"[^\W_]+", text.casefold())


class LexicalEncoder:
    version = "hash-v1"

    def encode(self, texts):
        vectors = []
        for text in texts:
            values = [0] * DIMENSIONS
            for token in tokens(text):
                digest = hashlib.blake2b(token.encode(), digest_size=4).digest()
                values[int.from_bytes(digest[:2], "big") % DIMENSIONS] += 1 if digest[2] & 1 else -1
            vectors.append(values)
        return vectors


class OllamaEncoder:
    def __init__(self, client: httpx.Client, model: str):
        self.client = client
        self.model = model
        self.version = f"ollama:{model}"

    def encode(self, texts):
        if not texts:
            return []
        answer = self.client.post("/api/embed", json={
            "model": self.model, "input": texts, "truncate": False,
        })
        answer.raise_for_status()
        return answer.json()["embeddings"]


def vector(values) -> str:
    if len(values) != DIMENSIONS or not all(type(value) in (float, int) and isfinite(value) for value in values):
        raise ValueError(f"Expected {DIMENSIONS} finite embedding components")
    length = hypot(*values)
    if not isfinite(length) or length == 0:
        raise ValueError("An embedding needs a finite, nonzero norm")
    return json.dumps([value / length for value in values], separators=(",", ":"), allow_nan=False)


def install(db, *, temporary=False):
    mode = "TEMP " if temporary else ""
    db.execute(f"""
        CREATE {mode}TABLE IF NOT EXISTS academy_semantic_chunks (
            tenant text NOT NULL, version text NOT NULL, id text NOT NULL,
            passage text NOT NULL, embedding vector(384) NOT NULL,
            PRIMARY KEY (tenant, version, id)
        )
    """)
    db.execute("""
        CREATE INDEX IF NOT EXISTS academy_semantic_hnsw
        ON academy_semantic_chunks USING hnsw (embedding vector_cosine_ops)
    """)


def reindex(db, tenant, records, encoder):
    ids = [row["id"] for row in records]
    if not 1 <= len(records) <= 1000 or len(set(ids)) != len(ids):
        raise ValueError("Expected 1–1000 unique record identifiers")
    embeddings = encoder.encode([row["text"] for row in records])
    if len(records) != len(embeddings):
        raise ValueError("Expected one embedding per passage")
    rows = [(tenant, encoder.version, row["id"], row["text"], vector(value))
            for row, value in zip(records, embeddings)]
    with db.transaction(), db.cursor() as cursor:
        # Serialize replacements of the same scoped corpus, including the first ingest.
        cursor.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
                       (json.dumps([tenant, encoder.version]),))
        cursor.execute("DELETE FROM academy_semantic_chunks WHERE tenant=%s AND version=%s", (tenant, encoder.version))
        cursor.executemany("INSERT INTO academy_semantic_chunks VALUES (%s,%s,%s,%s,%s::vector)", rows)
    return len(rows)


def nearest(db, tenant, version, embedding, k, *, approximate, explain=False):
    if not 1 <= k <= 50:
        raise ValueError("K must be between 1 and 50")
    candidate = vector(embedding)
    # MATERIALIZED is the exact reference: scope first and compute every in-scope distance.
    if approximate:
        statement = """
            SELECT id, passage, embedding <=> %s::vector AS distance FROM academy_semantic_chunks
            WHERE tenant=%s AND version=%s ORDER BY distance LIMIT %s
        """
    else:
        statement = """
            WITH scoped AS MATERIALIZED (
                SELECT id, passage, embedding FROM academy_semantic_chunks WHERE tenant=%s AND version=%s
            )
            SELECT id, passage, embedding <=> %s::vector AS distance
            FROM scoped ORDER BY distance, id LIMIT %s
        """
    arguments = (candidate, tenant, version, k) if approximate else (tenant, version, candidate, k)
    if explain:
        return "\n".join(row[0] for row in db.execute("EXPLAIN " + statement, arguments))
    return [{"id": identifier, "text": text, "distance": distance}
            for identifier, text, distance in db.execute(statement, arguments)]


def hybrid(db, tenant, query, encoder, k):
    query_vector, = encoder.encode([query])
    semantic = nearest(db, tenant, encoder.version, query_vector, min(k * 3, 50), approximate=True)
    lexical = db.execute("""
        WITH query AS (SELECT websearch_to_tsquery('simple', %s) AS term)
        SELECT id, passage FROM academy_semantic_chunks CROSS JOIN query
        WHERE tenant=%s AND version=%s AND to_tsvector('simple', passage) @@ term
        ORDER BY ts_rank_cd(to_tsvector('simple', passage), term) DESC,id LIMIT %s
    """, (query, tenant, encoder.version, min(k * 3, 50))).fetchall()
    scores, records = defaultdict(float), {}
    rankings = [[(row["id"], row["text"]) for row in semantic], lexical]
    for ranking in rankings:
        for index, (identifier, text) in enumerate(ranking, start=1):
            scores[identifier] += 1 / (60 + index)
            records[identifier] = text
    terms = set(tokens(query))
    fused = sorted(records, key=lambda identifier: (-scores[identifier], identifier))[:min(k * 3, 50)]
    reranked = sorted(fused, key=lambda identifier: -len(terms.intersection(tokens(records[identifier]))))
    return [{"id": identifier, "text": records[identifier]} for identifier in reranked[:k]]


def compare(db, tenant, encoder, question, k):
    embedding, = encoder.encode([question])
    elapsed = {}
    ranked = {}
    for mode in ("exact", "ann"):
        start = perf_counter()
        ranked[mode] = nearest(db, tenant, encoder.version, embedding, k, approximate=mode == "ann")
        elapsed[mode] = round((perf_counter() - start) * 1000, 3)
    reference = {row["id"] for row in ranked["exact"]}
    ann = {row["id"] for row in ranked["ann"]}
    plan = nearest(db, tenant, encoder.version, embedding, k, approximate=True, explain=True)
    return {"recall": len(reference & ann) / len(reference) if reference else None,
            "ann_uses_hnsw": "Index Scan using academy_semantic_hnsw" in plan,
            "elapsed_ms": elapsed, "results": ranked}


def main():
    parser = ArgumentParser()
    parser.add_argument("tenant")
    parser.add_argument("--ollama-model")
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("index").add_argument("corpus", type=Path)
    for action in ("compare", "search"):
        subcommand = commands.add_parser(action)
        subcommand.add_argument("question")
        subcommand.add_argument("--k", type=int, default=3, choices=range(1, 21), metavar="1–20")
    args = parser.parse_args()
    dsn = os.environ.get("ACADEMY_PGVECTOR_DSN")
    if not dsn:
        parser.exit(2, "Set ACADEMY_PGVECTOR_DSN to an isolated lab database\n")
    try:
        with httpx.Client(base_url="http://127.0.0.1:11434", timeout=30) as client, psycopg.connect(dsn) as db:
            encoder = OllamaEncoder(client, args.ollama_model) if args.ollama_model else LexicalEncoder()
            if args.action == "index":
                install(db)
                data = {"indexed": reindex(db, args.tenant, json.loads(args.corpus.read_text()), encoder)}
            else:
                db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
                # Force the lab's ANN path on a tiny corpus; the exact reference still materializes its scope.
                db.execute("SET LOCAL enable_seqscan = off")
                db.execute("SET LOCAL enable_sort = off")
                db.execute("SET LOCAL hnsw.iterative_scan = strict_order")
                data = (
                    compare(db, args.tenant, encoder, args.question, args.k)
                    if args.action == "compare" else hybrid(db, args.tenant, args.question, encoder, args.k)
                )
    except (OSError, ValueError, httpx.HTTPError, psycopg.Error) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
