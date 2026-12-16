"""Read-only MCP server for one operator-configured invoice tenant."""
from argparse import ArgumentParser
from contextlib import closing
from pathlib import Path
import re
import sqlite3

from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel

EVENT_PATTERN = re.compile(r"[a-zA-Z0-9_-]{1,64}")


class InvoiceStatus(BaseModel):
    event_id: str
    status: str


def build_server(database: Path, tenant: str) -> FastMCP:
    server = FastMCP("document-hub", log_level="WARNING")
    uri = f"{database.resolve().as_uri()}?mode=ro"

    def status(event_id: str) -> InvoiceStatus:
        if EVENT_PATTERN.fullmatch(event_id) is None:
            raise ValueError("Invalid invoice event identifier")
        with closing(sqlite3.connect(uri, uri=True)) as connection:
            row = connection.execute(
                "SELECT status FROM invoice_jobs WHERE tenant=? AND event=?", (tenant, event_id),
            ).fetchone()
        return InvoiceStatus(event_id=event_id, status=row[0] if row else "unavailable")

    @server.tool()
    def invoice_status(event_id: str) -> InvoiceStatus:
        """Read the status of an invoice event in the server's configured tenant."""
        return status(event_id)

    @server.resource("invoice://events/{event_id}", mime_type="application/json")
    def invoice_resource(event_id: str) -> str:
        """Return the read-only status resource for an invoice event."""
        return status(event_id).model_dump_json()

    return server


def main():
    parser = ArgumentParser()
    parser.add_argument("database", type=Path)
    parser.add_argument("tenant")
    arguments = parser.parse_args()
    if not arguments.database.is_file() or not arguments.tenant.strip():
        parser.exit(2, "Expected an existing workflow database and tenant\n")
    build_server(arguments.database, arguments.tenant).run(transport="stdio")


if __name__ == "__main__":
    main()
