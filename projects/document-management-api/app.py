"""Standalone document management lab backed by PostgreSQL and SQLAlchemy."""
from contextlib import asynccontextmanager
import hashlib
import os
import re
import secrets
from typing import Literal, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Path, Query, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import ForeignKey, String, create_engine, delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from schema_admin import require_current

ROLES = {"admin": {"read", "write", "users"}, "editor": {"read", "write"}, "reader": {"read"}}
ETAG = re.compile(r'"([1-9][0-9]{0,9})"')


class Base(DeclarativeBase):
    pass


class Document(Base):
    __tablename__ = "management_documents"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(120))
    revision: Mapped[int] = mapped_column(default=1)


class Account(Base):
    __tablename__ = "management_users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(48), unique=True)
    role: Mapped[str] = mapped_column(String(10))
    token_digest: Mapped[str] = mapped_column(String(64), unique=True)


class AuditEvent(Base):
    __tablename__ = "management_audit"
    id: Mapped[int] = mapped_column(primary_key=True)
    actor_id: Mapped[int] = mapped_column(ForeignKey("management_users.id"))
    document_id: Mapped[int]
    action: Mapped[str] = mapped_column(String(12))
    revision: Mapped[int]


class AuditView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    actor_id: int
    document_id: int
    action: str
    revision: int


class DocumentInput(BaseModel):
    title: str = Field(min_length=1, max_length=120)


class DocumentOutput(DocumentInput):
    model_config = ConfigDict(from_attributes=True)
    id: int
    revision: int


class DocumentPage(BaseModel):
    documents: list[DocumentOutput]
    through: int
    next_after: Optional[int]


class UserInput(BaseModel):
    username: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,48}$")
    role: Literal["reader", "editor"]


class UserView(UserInput):
    id: int
    role: Literal["reader", "editor", "admin"]


class UserCreated(UserView):
    token: str


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def require_revision(value: Optional[str] = Header(default=None, alias="If-Match")) -> int:
    if value is None:
        raise HTTPException(428, "If-Match is required")
    match = ETAG.fullmatch(value)
    if not match or int(match[1]) > 2_147_483_647:
        raise HTTPException(400, "Expected one quoted revision")
    return int(match[1])


def create_app(dsn: Optional[str] = None, admin_token: Optional[str] = None, *, connect_args=None, require_migrations: Optional[bool] = None) -> FastAPI:
    dsn = dsn if dsn is not None else os.environ.get("DOCUMENTS_DSN", "")
    admin_token = admin_token if admin_token is not None else os.environ.get("DOCUMENTS_ADMIN_TOKEN", "")
    if not dsn.startswith("postgresql+psycopg://") or len(admin_token) < 32:
        raise ValueError("Set a PostgreSQL psycopg URL and an admin token of at least 32 characters")
    if require_migrations is None:
        require_migrations = os.environ.get("DOCUMENTS_REQUIRE_MIGRATIONS") == "1"
    engine = create_engine(dsn, connect_args=connect_args or {}, hide_parameters=True, pool_pre_ping=True)
    session_factory = sessionmaker(engine, expire_on_commit=False)

    @asynccontextmanager
    async def lifespan(app):
        try:
            if require_migrations:
                with engine.connect() as connection:
                    require_current(connection)
            else:
                Base.metadata.create_all(engine)
            with session_factory.begin() as db:
                seed = insert(Account).values(
                    username="bootstrap-admin", role="admin", token_digest=digest(admin_token),
                )
                db.execute(seed.on_conflict_do_update(
                    index_elements=[Account.username], set_={"token_digest": seed.excluded.token_digest},
                ))
            yield
        finally:
            engine.dispose()

    app = FastAPI(title="Document Management REST API", lifespan=lifespan)
    bearer = HTTPBearer(auto_error=False)

    def get_db():
        with session_factory() as db:
            yield db

    def authorize(action: str):
        def authorized(
            auth: Optional[HTTPAuthorizationCredentials] = Depends(bearer),
            db: Session = Depends(get_db),
        ):
            account = db.scalar(select(Account).where(
                Account.token_digest == digest(auth.credentials),
            )) if auth else None
            if account is None:
                raise HTTPException(401, "Authentication required", headers={"WWW-Authenticate": "Bearer"})
            if action not in ROLES.get(account.role, set()):
                raise HTTPException(403, "Operation not permitted")
            return account
        return Depends(authorized)

    @app.post("/users", response_model=UserCreated, status_code=201,
              dependencies=[authorize("users")], operation_id="createUser")
    def create_user(user: UserInput, response: Response, db: Session = Depends(get_db)):
        token = secrets.token_urlsafe(32)
        row = db.execute(insert(Account).values(
            username=user.username, role=user.role, token_digest=digest(token),
        ).on_conflict_do_nothing(index_elements=[Account.username]).returning(Account.id)).scalar_one_or_none()
        if row is None:
            raise HTTPException(409, "Username already exists")
        db.commit()
        response.headers["Cache-Control"] = "no-store"
        return {"id": row, "username": user.username, "role": user.role, "token": token}

    @app.get("/users", response_model=list[UserView], dependencies=[authorize("users")], operation_id="listUsers")
    def list_users(limit: int = Query(50, ge=1, le=100), db: Session = Depends(get_db)):
        return [
            {"id": item.id, "username": item.username, "role": item.role}
            for item in db.scalars(select(Account).order_by(Account.id).limit(limit))
        ]

    @app.post("/documents", response_model=DocumentOutput, status_code=201,
              operation_id="createDocument")
    def create_document(document: DocumentInput, response: Response, actor: Account = authorize("write"),
                        db: Session = Depends(get_db)):
        row = Document(title=document.title)
        db.add(row)
        db.flush()
        db.add(AuditEvent(actor_id=actor.id, document_id=row.id, action="created", revision=row.revision))
        db.commit()
        response.headers["Location"] = str(app.url_path_for("get_document", identifier=row.id))
        response.headers["ETag"] = f'"{row.revision}"'
        return row

    @app.get("/documents", response_model=DocumentPage,
             dependencies=[authorize("read")], operation_id="listDocuments")
    def list_documents(
        limit: int = Query(10, ge=1, le=50),
        after: int = Query(0, ge=0, le=2_147_483_647),
        through: Optional[int] = Query(None, ge=0, le=2_147_483_647),
        db: Session = Depends(get_db),
    ):
        if after and through is None:
            raise HTTPException(400, "Reuse through when continuing a page")
        ceiling = through if through is not None else db.scalar(select(func.max(Document.id))) or 0
        if after > ceiling:
            raise HTTPException(400, "Invalid page bounds")
        rows = list(db.scalars(
            select(Document).where(Document.id > after, Document.id <= ceiling)
            .order_by(Document.id).limit(limit + 1),
        ))
        return {"documents": rows[:limit], "through": ceiling,
                "next_after": rows[limit - 1].id if len(rows) > limit else None}

    @app.get("/documents/{identifier}", response_model=DocumentOutput,
             dependencies=[authorize("read")], operation_id="getDocument")
    def get_document(response: Response, identifier: int = Path(ge=1, le=2_147_483_647),
                     db: Session = Depends(get_db)):
        row = db.get(Document, identifier)
        if row is None:
            raise HTTPException(404, "Document not found")
        response.headers["ETag"] = f'"{row.revision}"'
        return row

    @app.patch("/documents/{identifier}", response_model=DocumentOutput,
               operation_id="updateDocument")
    def update_document(document: DocumentInput, response: Response,
                        identifier: int = Path(ge=1, le=2_147_483_647),
                        revision: int = Depends(require_revision), actor: Account = authorize("write"),
                        db: Session = Depends(get_db)):
        row = db.execute(update(Document).where(
            Document.id == identifier, Document.revision == revision,
        ).values(title=document.title, revision=Document.revision + 1).returning(Document)).scalar_one_or_none()
        if row is None:
            raise HTTPException(412, "Document revision did not match")
        db.add(AuditEvent(actor_id=actor.id, document_id=row.id, action="updated", revision=row.revision))
        db.commit()
        response.headers["ETag"] = f'"{row.revision}"'
        return row

    @app.delete("/documents/{identifier}", status_code=204, operation_id="deleteDocument")
    def delete_document(identifier: int = Path(ge=1, le=2_147_483_647),
                        revision: int = Depends(require_revision), actor: Account = authorize("write"),
                        db: Session = Depends(get_db)):
        deleted_revision = db.execute(delete(Document).where(
            Document.id == identifier, Document.revision == revision,
        ).returning(Document.revision)).scalar_one_or_none()
        if deleted_revision is None:
            raise HTTPException(412, "Document revision did not match")
        db.add(AuditEvent(actor_id=actor.id, document_id=identifier, action="deleted", revision=deleted_revision))
        db.commit()
        return Response(status_code=204)

    @app.get("/audit", response_model=list[AuditView], dependencies=[authorize("users")],
             operation_id="listAuditEvents")
    def list_audit(limit: int = Query(50, ge=1, le=100), db: Session = Depends(get_db)):
        return list(db.scalars(select(AuditEvent).order_by(AuditEvent.id).limit(limit)))

    return app
