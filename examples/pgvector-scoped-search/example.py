import os

import psycopg

def lookup(connection, tenant: str, version: str, vector: str) -> str:
    row = connection.execute(
        """
        SELECT id FROM vector_lab
        WHERE tenant = %s AND version = %s
        ORDER BY embedding <=> %s::vector, id
        LIMIT 1
        """,
        (tenant, version, vector),
    ).fetchone()
    return row[0] if row else ""

if __name__ == "__main__":
    with psycopg.connect(os.environ["ACADEMY_PGVECTOR_DSN"]) as connection:
        connection.execute(
            "CREATE TEMP TABLE vector_lab (tenant text, version text, id text, embedding vector(2))"
        )
        with connection.cursor() as cursor:
            cursor.executemany("INSERT INTO vector_lab VALUES (%s, %s, %s, %s::vector)", [
                ("office", "v1", "manual", "[0.8,0.2]"),
                ("office", "v1", "other", "[0,1]"),
                ("warehouse", "v1", "private", "[1,0]"),
                ("office", "v2", "obsolete", "[1,0]"),
            ])
        result = lookup(connection, "office", "v1", "[1,0]")
        assert result == "manual"
        assert lookup(connection, "absent", "v1", "[1,0]") == ""
        print(result)
