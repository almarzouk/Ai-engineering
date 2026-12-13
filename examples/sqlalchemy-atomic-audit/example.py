from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

def register(engine, document_id, event_id):
    with engine.begin() as connection:
        connection.execute(text("INSERT INTO documents VALUES (:id)"), {"id": document_id})
        connection.execute(text("INSERT INTO events VALUES (:id)"), {"id": event_id})

if __name__ == "__main__":
    engine = create_engine("sqlite://")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE documents (id integer primary key)"))
        connection.execute(text("CREATE TABLE events (id integer primary key)"))
    register(engine, 1, 7)
    try:
        register(engine, 2, 7)
    except IntegrityError:
        pass
    else:
        raise AssertionError("Expected duplicate audit event")
    with engine.connect() as connection:
        print(connection.scalar(text("SELECT count(*) FROM documents")),
              connection.scalar(text("SELECT count(*) FROM events")))
    engine.dispose()
