import asyncio
from pathlib import Path
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.server.fastmcp import FastMCP

server = FastMCP("invoice-classroom")

@server.tool()
def status_lookup(event_id: str) -> str:
    """Return a synthetic invoice status."""
    return "pending_review" if event_id == "E-1" else "unavailable"

async def discover():
    params = StdioServerParameters(
        command=sys.executable, args=[str(Path(__file__).resolve()), "--server"],
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = (await session.list_tools()).tools
            assert len(tools) == 1
            tool = tools[0]
            print(tool.name, tool.inputSchema["required"][0])

if __name__ == "__main__":
    if "--server" in sys.argv:
        server.run(transport="stdio")
    else:
        asyncio.run(discover())
