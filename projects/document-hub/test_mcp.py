from importlib.util import find_spec
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

if find_spec("mcp") is None:
    raise unittest.SkipTest("Install requirements-mcp.txt under Python 3.12 to test MCP")

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from pydantic import AnyUrl

from mcp_client import SERVER, lookup
from workflow import process_one, submit


SAMPLE = Path(__file__).resolve().parents[2] / "datasets" / "invoice-text" / "invoice-ar.txt"


class McpHubTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.database = Path(directory.name) / "workflow.db"
        submit(self.database, "office", "E-1", SAMPLE, 100)
        process_one(self.database, "office", clock=lambda: 100)
        submit(self.database, "warehouse", "E-1", SAMPLE, 101)

    async def test_stdio_client_isolates_tenants(self):
        office = await lookup(self.database, "office", "E-1")
        warehouse = await lookup(self.database, "warehouse", "E-1")
        missing = await lookup(self.database, "another", "E-1")
        self.assertEqual(office, {"event_id": "E-1", "status": "pending_review"})
        self.assertEqual(warehouse, {"event_id": "E-1", "status": "queued"})
        self.assertEqual(missing, {"event_id": "E-1", "status": "unavailable"})

    async def test_only_read_tool_is_advertised_and_resource_is_scoped(self):
        args = StdioServerParameters(
            command=sys.executable, args=[str(SERVER), str(self.database), "another"],
        )
        async with stdio_client(args) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = (await session.list_tools()).tools
                self.assertEqual([tool.name for tool in tools], ["invoice_status"])
                self.assertEqual(tools[0].inputSchema["required"], ["event_id"])
                bad = await session.call_tool("invoice_status", {"event_id": "bad id"})
                self.assertTrue(bad.isError)
                resource = await session.read_resource(AnyUrl("invoice://events/E-1"))
                self.assertEqual(json.loads(resource.contents[0].text)["status"], "unavailable")
