from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import Column, String, create_engine, text

if __name__ == "__main__":
    engine = create_engine("sqlite://")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE documents (id integer primary key)"))
        connection.execute(text("INSERT INTO documents (id) VALUES (1)"))
        migration = Operations(MigrationContext.configure(connection))
        migration.add_column("documents", Column("state", String(16), nullable=False, server_default="draft"))
        connection.execute(text("INSERT INTO documents (id) VALUES (2)"))
        result = connection.execute(text("SELECT id,state FROM documents ORDER BY id")).all()
        assert result == [(1, "draft"), (2, "draft")]
        print(result)
    engine.dispose()
