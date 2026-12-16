"""Local multi-tenant HTTP lab with bearer membership and SQLite quotas."""
from contextlib import closing
from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import sqlite3
import time
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field

from api import DocumentInput, DocumentOutput, SCHEMA_VERSION, add_document, find_document, migrate
from operations import install_operations

ROLES = {"reader": frozenset({"read"}), "editor": frozenset({"read", "write"})}


class Member(BaseModel):
    model_config = ConfigDict(extra="forbid")
    subject: str = Field(min_length=1)
    token_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    tenants: dict[str, str]


class Directory(BaseModel):
    model_config = ConfigDict(extra="forbid")
    members: list[Member]


@dataclass(frozen=True)
class Policy:
    max_requests: int = 20
    window_seconds: int = 60

    def __post_init__(self):
        if self.max_requests <= 0 or self.window_seconds <= 0:
            raise ValueError("Quota parameters must be positive")


def reserve(database: Path, tenant: str, now: int, policy: Policy) -> Optional[int]:
    window = now // policy.window_seconds
    with closing(sqlite3.connect(database)) as connection, connection:
        result = connection.execute(
            """
            INSERT INTO enterprise_quota (tenant, window, used) VALUES (?, ?, 1)
            ON CONFLICT(tenant) DO UPDATE SET window=excluded.window,
              used=CASE WHEN enterprise_quota.window < excluded.window
                        THEN 1 ELSE enterprise_quota.used+1 END
            WHERE enterprise_quota.window < excluded.window
               OR (enterprise_quota.window=excluded.window AND enterprise_quota.used<?)
            """,
            (tenant, window, policy.max_requests),
        )
        if result.rowcount:
            return None
        current, = connection.execute(
            "SELECT window FROM enterprise_quota WHERE tenant=?", (tenant,),
        ).fetchone()
        return (max(current, window) + 1) * policy.window_seconds - now


def create_app(
    database: Optional[Path] = None,
    directory: Optional[Directory] = None,
    *,
    policy: Policy = Policy(),
    clock=time.time,
) -> FastAPI:
    database = database if database is not None else Path(os.environ.get("HUB_DATABASE", "hub.db"))
    if directory is None:
        location = os.environ.get("HUB_MEMBERS_FILE", "").strip()
        if not location:
            raise ValueError("HUB_MEMBERS_FILE must point to a local membership directory")
        try:
            directory = Directory.model_validate_json(Path(location).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raise ValueError("Invalid local membership directory") from None
    credentials = {member.token_sha256: member for member in directory.members}
    if len(credentials) != len(directory.members):
        raise ValueError("Duplicate bearer token digest")
    if any(not set(item.tenants.values()).issubset(ROLES) for item in directory.members):
        raise ValueError("Unsupported membership role")
    migrate(database)
    with closing(sqlite3.connect(database)) as connection, connection:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS enterprise_quota "
            "(tenant TEXT PRIMARY KEY NOT NULL, window INTEGER NOT NULL, used INTEGER NOT NULL)"
        )
    app = FastAPI(title="Enterprise Document Hub Lab")
    bearer = HTTPBearer(auto_error=False)

    def authorize(action: str):
        def scoped_tenant(
            tenant: str, supplied: Optional[HTTPAuthorizationCredentials] = Depends(bearer),
        ) -> str:
            digest = hashlib.sha256(supplied.credentials.encode()).hexdigest() if supplied else ""
            member = credentials.get(digest)
            if member is None:
                raise HTTPException(401, "Authentication required", headers={"WWW-Authenticate": "Bearer"})
            role = member.tenants.get(tenant)
            if role is None or action not in ROLES[role]:
                raise HTTPException(403, "Operation not permitted")
            retry_after = reserve(database, tenant, int(clock()), policy)
            if retry_after is not None:
                raise HTTPException(429, "Tenant quota exceeded", headers={"Retry-After": str(retry_after)})
            return tenant
        return scoped_tenant

    @app.post("/tenants/{tenant}/documents", status_code=201, response_model=DocumentOutput)
    def register(document: DocumentInput, response: Response, scope: str = Depends(authorize("write"))):
        saved = add_document(database, scope, document)
        if saved is None:
            raise HTTPException(409, "Document identifier already exists")
        response.headers["Location"] = str(app.url_path_for("lookup", tenant=scope, identifier=document.id))
        return saved

    @app.get("/tenants/{tenant}/documents/{identifier}", response_model=DocumentOutput)
    def lookup(identifier: str, scope: str = Depends(authorize("read"))):
        saved = find_document(database, scope, identifier)
        if saved is None:
            raise HTTPException(404, "Document not found")
        return saved

    install_operations(app, database, SCHEMA_VERSION, 2)
    return app
