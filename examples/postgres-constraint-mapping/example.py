import os

import psycopg

def translate(error: psycopg.Error) -> int:
    if error.sqlstate == "23505" and error.diag.constraint_name == "uq_lab_username":
        return 409
    raise error

if __name__ == "__main__":
    with psycopg.connect(os.environ["ACADEMY_PGVECTOR_DSN"], autocommit=True) as db:
        db.execute(
            "CREATE TEMP TABLE users_lab (username text, CONSTRAINT uq_lab_username UNIQUE (username))"
        )
        db.execute("INSERT INTO users_lab VALUES (%s)", ("reviewer",))
        try:
            db.execute("INSERT INTO users_lab VALUES (%s)", ("reviewer",))
        except psycopg.Error as error:
            status = translate(error)
        else:
            raise AssertionError("Expected PostgreSQL unique constraint")
        print(status, db.execute("SELECT count(*) FROM users_lab").fetchone()[0])
