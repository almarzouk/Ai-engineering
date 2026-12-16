from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

if __name__ == "__main__":
    engine = create_engine("sqlite://")
    rejected = []
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE imports (id integer primary key)"))
        for identifier in (1, 1, 2):
            try:
                with connection.begin_nested():
                    connection.execute(text("INSERT INTO imports VALUES (:id)"), {"id": identifier})
            except IntegrityError:
                rejected.append(identifier)
    with engine.connect() as connection:
        ids = list(connection.scalars(text("SELECT id FROM imports ORDER BY id")))
    assert ids == [1, 2]
    print(ids, rejected)
    engine.dispose()
