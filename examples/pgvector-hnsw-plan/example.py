import os
import psycopg

if __name__ == "__main__":
    with psycopg.connect(os.environ["ACADEMY_PGVECTOR_DSN"]) as db:
        db.execute("CREATE TEMP TABLE ann_lab (id int, embedding vector(2))")
        db.execute("INSERT INTO ann_lab VALUES (1,'[1,0]'),(2,'[0,1]')")
        db.execute("CREATE INDEX ann_lab_hnsw ON ann_lab USING hnsw (embedding vector_cosine_ops)")
        db.execute("SET LOCAL enable_seqscan = off")
        sql = "SELECT id FROM ann_lab ORDER BY embedding <=> %s::vector LIMIT 1"
        plan = db.execute("EXPLAIN " + sql, ("[1,0]",)).fetchall()
        assert any("ann_lab_hnsw" in row[0] for row in plan)
        assert db.execute(sql, ("[1,0]",)).fetchone() == (1,)
        print("HNSW index used")
