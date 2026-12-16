"""Run explicit schema upgrades for the PostgreSQL lab."""
from argparse import ArgumentParser
import os
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine


def alembic_config(connection):
    config = Config()
    config.set_main_option("script_location", str(Path(__file__).with_name("migrations")))
    config.attributes["connection"] = connection
    return config


def upgrade_schema(connection, revision="head"):
    command.upgrade(alembic_config(connection), revision)


def require_current(connection):
    wanted = set(ScriptDirectory.from_config(alembic_config(connection)).get_heads())
    installed = set(MigrationContext.configure(connection).get_current_heads())
    if installed != wanted:
        raise RuntimeError("Run schema_admin.py before starting the migration-managed service")


def main():
    parser = ArgumentParser()
    parser.add_argument("--revision", default="head")
    args = parser.parse_args()
    dsn = os.environ.get("DOCUMENTS_DSN", "")
    if not dsn.startswith("postgresql+psycopg://"):
        parser.exit(2, "Set DOCUMENTS_DSN to an isolated lab database\n")
    engine = create_engine(dsn, hide_parameters=True)
    try:
        with engine.begin() as connection:
            upgrade_schema(connection, args.revision)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
