"""Local document metadata API for step two of the hub."""
from contextlib import closing
from dataclasses import dataclass
import os
from pathlib import Path
import sqlite3
from typing import Optional

from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, Field

from operations import install_operations

SCHEMA_VERSION = 2


@dataclass(frozen=True)
class Settings:
    database: Path
    tenant: str
    readiness_timeout: int = 2

    @classmethod
    def from_env(cls):
        database = os.environ.get("HUB_DATABASE", "hub.db").strip()
        tenant = os.environ.get("HUB_TENANT", "office").strip()
        if not database or not tenant:
            raise ValueError("HUB_DATABASE and HUB_TENANT must be non-empty")
        try:
            readiness_timeout = int(os.environ.get("HUB_READY_TIMEOUT", "2"))
        except ValueError:
            raise ValueError("HUB_READY_TIMEOUT must be an integer") from None
        if not 1 <= readiness_timeout <= 5:
            raise ValueError("HUB_READY_TIMEOUT must be between 1 and 5")
        return cls(Path(database), tenant, readiness_timeout)


class DocumentInput(BaseModel):
    id: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,64}$")
    title: str = Field(min_length=1, max_length=120)
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")


class DocumentOutput(DocumentInput):
    state: str


def migrate(database: Path) -> None:
    with closing(sqlite3.connect(database, isolation_level=None)) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        if version > SCHEMA_VERSION:
            raise ValueError("Unsupported database schema version")
        if version == 0:
            connection.execute(
                "CREATE TABLE documents ("
                "tenant TEXT NOT NULL, id TEXT NOT NULL, title TEXT NOT NULL,"
                "sha256 TEXT NOT NULL, PRIMARY KEY (tenant, id))"
            )
            connection.execute("PRAGMA user_version = 1")
        if version < 2:
            connection.execute(
                "ALTER TABLE documents ADD COLUMN state TEXT NOT NULL DEFAULT 'pending'"
            )
            connection.execute("PRAGMA user_version = 2")


def add_document(database: Path, tenant: str, document: DocumentInput) -> Optional[dict]:
    with closing(sqlite3.connect(database)) as connection, connection:
        result = connection.execute(
            "INSERT INTO documents (tenant, id, title, sha256) VALUES (?, ?, ?, ?) "
            "ON CONFLICT (tenant, id) DO NOTHING",
            (tenant, document.id, document.title, document.sha256),
        )
        if result.rowcount == 0:
            return None
    return {**document.model_dump(), "state": "pending"}


def find_document(database: Path, tenant: str, identifier: str) -> Optional[dict]:
    with closing(sqlite3.connect(database)) as connection:
        connection.row_factory = sqlite3.Row
        row = connection.execute(
            "SELECT id, title, sha256, state FROM documents WHERE tenant = ? AND id = ?",
            (tenant, identifier),
        ).fetchone()
    return dict(row) if row is not None else None


def create_app(settings: Optional[Settings] = None) -> FastAPI:
    settings = settings or Settings.from_env()
    migrate(settings.database)
    app = FastAPI(title="Intelligent Business Document Hub")

    @app.post("/documents", status_code=201, response_model=DocumentOutput)
    def register(document: DocumentInput, response: Response) -> dict:
        saved = add_document(settings.database, settings.tenant, document)
        if saved is None:
            raise HTTPException(409, "Document identifier already exists")
        response.headers["Location"] = f"/documents/{document.id}"
        return saved

    @app.get("/documents/{identifier}", response_model=DocumentOutput)
    def lookup(identifier: str) -> dict:
        saved = find_document(settings.database, settings.tenant, identifier)
        if saved is None:
            raise HTTPException(404, "Document not found")
        return saved

    install_operations(app, settings.database, SCHEMA_VERSION, settings.readiness_timeout)
    return app
