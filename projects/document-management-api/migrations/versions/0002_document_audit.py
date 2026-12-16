"""Add audit events without changing existing document data."""

from alembic import op
from sqlalchemy import Column, ForeignKey, Integer, String

revision = "0002_document_audit"
down_revision = "0001_management_tables"


def upgrade():
    op.create_table(
        "management_audit",
        Column("id", Integer, primary_key=True),
        Column("actor_id", Integer, ForeignKey("management_users.id"), nullable=False),
        Column("document_id", Integer, nullable=False),
        Column("action", String(12), nullable=False),
        Column("revision", Integer, nullable=False),
    )


def downgrade():
    op.drop_table("management_audit")
