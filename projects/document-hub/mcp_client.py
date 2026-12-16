"""Discover and call the local document hub status tool over MCP stdio."""
from argparse import ArgumentParser
import asyncio
import json
from pathlib import Path
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER = Path(__file__).with_name("mcp_server.py")


async def lookup(database: Path, tenant: str, event_id: str) -> dict:
    parameters = StdioServerParameters(
        command=sys.executable, args=[str(SERVER), str(database.resolve()), tenant],
    )
    async with stdio_client(parameters) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = (await session.list_tools()).tools
            if "invoice_status" not in {tool.name for tool in tools}:
                raise RuntimeError("The server did not advertise invoice_status")
            result = await session.call_tool("invoice_status", {"event_id": event_id})
            if result.isError:
                raise RuntimeError("Invoice status tool failed")
            structured = result.structuredContent
            if (
                not isinstance(structured, dict)
                or set(structured) != {"event_id", "status"}
                or structured["event_id"] != event_id
                or not isinstance(structured["status"], str)
            ):
                raise ValueError("Unexpected invoice status response")
            return structured


def main():
    parser = ArgumentParser()
    parser.add_argument("database", type=Path)
    parser.add_argument("tenant")
    parser.add_argument("event_id")
    arguments = parser.parse_args()
    result = asyncio.run(lookup(arguments.database, arguments.tenant, arguments.event_id))
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
