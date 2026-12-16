import asyncio
import contextlib
import logging
import socket

import httpx
import uvicorn
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from mcp.server.fastmcp import FastMCP

logging.disable(logging.CRITICAL)  # keep the SDK's own logs out of the lesson output
ACCEPT = "application/json, text/event-stream"


def build_server(stateless: bool) -> FastMCP:
    server = FastMCP("invoice-http", stateless_http=stateless, json_response=True)

    @server.tool()
    def status_lookup(event_id: str) -> str:
        """Return a synthetic invoice status."""
        return "pending_review" if event_id == "E-1" else "unavailable"

    return server


@contextlib.asynccontextmanager
async def serve(server: FastMCP):
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))  # port 0: the OS picks a free port; loopback only
    app = uvicorn.Server(uvicorn.Config(server.streamable_http_app(), log_level="critical"))
    task = asyncio.create_task(app.serve(sockets=[sock]))
    while not app.started:
        await asyncio.sleep(0.01)
    try:
        yield f"http://127.0.0.1:{sock.getsockname()[1]}/mcp"
    finally:
        app.should_exit = True
        await task


async def run_client(url: str) -> str:
    async with streamable_http_client(url) as (read, write, get_session_id):
        async with ClientSession(read, write) as session:
            init = await session.initialize()
            tools = [tool.name for tool in (await session.list_tools()).tools]
            result = await session.call_tool("status_lookup", {"event_id": "E-1"})
            issued = "yes" if get_session_id() else "no"
            return f"protocol={init.protocolVersion} session_id={issued} tools={tools} result={result.content[0].text}"


async def probe(url: str) -> str:
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
    async with httpx.AsyncClient() as http:
        evil = await http.post(url, json=body, headers={"Accept": ACCEPT, "Origin": "http://evil.example"})
        bare = await http.post(url, json=body, headers={"Accept": ACCEPT})
    return f"bad Origin -> {evil.status_code}, tools/list without initialize -> {bare.status_code}"


async def main() -> None:
    for stateless in (False, True):
        async with serve(build_server(stateless)) as url:
            print("stateless" if stateless else "stateful", "|", await run_client(url))
            print("  probe |", await probe(url))


if __name__ == "__main__":
    asyncio.run(main())
