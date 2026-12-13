"""Initial accounts and document metadata."""

from alembic import op
from sqlalchemy import Column, Integer, String

revision = "0001_management_tables"
down_revision = None


def upgrade():
    op.create_table(
        "management_documents",
        Column("id", Integer, primary_key=True),
        Column("title", String(120), nullable=False),
        Column("revision", Integer, nullable=False),
    )
    op.create_table(
        "management_users",
        Column("id", Integer, primary_key=True),
        Column("username", String(48), nullable=False, unique=True),
        Column("role", String(10), nullable=False),
        Column("token_digest", String(64), nullable=False, unique=True),
    )


def downgrade():
    op.drop_table("management_users")
    op.drop_table("management_documents")
