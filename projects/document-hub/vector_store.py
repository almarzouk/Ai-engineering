"""Persist fixed-width embeddings and query only an explicit tenant and model version."""
from argparse import ArgumentParser
import json
from pathlib import Path
import os

import psycopg
from pypdf.errors import PdfReadError

from pdf_index import page_manifest
from search import HashEncoder, normalized

DIMENSION = 512
BASELINE_VERSION = "hash-v1"

SCHEMA = """
CREATE TABLE IF NOT EXISTS hub_vectors (
    tenant text NOT NULL,
    model_version text NOT NULL,
    chunk_id text NOT NULL,
    source_file text NOT NULL,
    page integer NOT NULL CHECK (page > 0),
    passage text NOT NULL,
    embedding vector(512) NOT NULL,
    PRIMARY KEY (tenant, model_version, chunk_id)
)
"""


def vector_parameter(values: tuple[float, ...]) -> str:
    if len(values) != DIMENSION:
        raise ValueError(f"Expected {DIMENSION} embedding dimensions")
    return json.dumps(normalized(values), separators=(",", ":"), allow_nan=False)


def install(connection) -> None:
    with connection.transaction():
        connection.execute("CREATE EXTENSION IF NOT EXISTS vector")
        connection.execute(SCHEMA)


def store_pdf(connection, tenant: str, source: Path) -> int:
    manifest = page_manifest(source)
    chunks = manifest["chunks"]
    vectors = HashEncoder().encode([chunk["text"] for chunk in chunks])
    rows = [
        (tenant, BASELINE_VERSION, chunk["id"], source.name, chunk["page"],
         chunk["text"], vector_parameter(vector))
        for chunk, vector in zip(chunks, vectors)
    ]
    if rows:
        with connection.transaction(), connection.cursor() as cursor:
            cursor.executemany(
                """
                INSERT INTO hub_vectors
                (tenant, model_version, chunk_id, source_file, page, passage, embedding)
                VALUES (%s, %s, %s, %s, %s, %s, %s::vector)
                ON CONFLICT (tenant, model_version, chunk_id) DO NOTHING
                """, rows,
            )
    return len(rows)


def nearest(connection, tenant: str, model_version: str, embedding, *, k: int = 3) -> list[dict]:
    if not 1 <= k <= 50:
        raise ValueError("Result limit must be between 1 and 50")
    parameter = vector_parameter(embedding)
    rows = connection.execute(
        """
        WITH scoped AS MATERIALIZED (
            SELECT chunk_id, source_file, page, passage, embedding
            FROM hub_vectors WHERE tenant = %s AND model_version = %s
        )
        SELECT chunk_id, source_file, page, passage, embedding <=> %s::vector AS distance
        FROM scoped ORDER BY distance, chunk_id LIMIT %s
        """,
        (tenant, model_version, parameter, k),
    ).fetchall()
    return [
        {"chunk_id": chunk_id, "file": source, "page": page, "text": text, "distance": distance}
        for chunk_id, source, page, text, distance in rows
    ]


def main():
    parser = ArgumentParser()
    parser.add_argument("tenant")
    subcommands = parser.add_subparsers(dest="action", required=True)
    add = subcommands.add_parser("index")
    add.add_argument("source", type=Path)
    query = subcommands.add_parser("query")
    query.add_argument("text")
    args = parser.parse_args()
    dsn = os.environ.get("ACADEMY_PGVECTOR_DSN")
    if not dsn:
        parser.exit(2, "Set ACADEMY_PGVECTOR_DSN to an isolated lab database\n")
    try:
        with psycopg.connect(dsn, autocommit=True) as connection:
            if args.action == "index":
                install(connection)
                output = {"indexed_chunks": store_pdf(connection, args.tenant, args.source)}
            else:
                vector, = HashEncoder().encode([args.text])
                output = nearest(connection, args.tenant, BASELINE_VERSION, vector)
    except (OSError, ValueError, PdfReadError, psycopg.Error) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
