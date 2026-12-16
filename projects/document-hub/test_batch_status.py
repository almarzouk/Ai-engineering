import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import httpx

from api import Settings, create_app
from batch_status import batch_status


class BatchStatusTests(unittest.IsolatedAsyncioTestCase):
    async def test_real_document_routes_report_present_and_missing_in_input_order(self):
        with TemporaryDirectory() as directory:
            app = create_app(Settings(Path(directory) / "hub.db", "office"))
            async with httpx.AsyncClient(
                base_url="http://hub.test", transport=httpx.ASGITransport(app=app),
            ) as client:
                created = await client.post("/documents", json={
                    "id": "D-1", "title": "Synthetic policy", "sha256": "a" * 64,
                })
                self.assertEqual(created.status_code, 201)
                result = await batch_status(client, ["missing", "D-1", "D-1"])
        self.assertEqual(result, [
            {"id": "missing", "status": "missing"},
            {"id": "D-1", "status": "found", "state": "pending"},
            {"id": "D-1", "status": "found", "state": "pending"},
        ])

    async def test_concurrency_is_bounded_and_wrong_response_id_is_rejected(self):
        active = peak = 0

        async def handler(request):
            nonlocal active, peak
            active += 1
            peak = max(active, peak)
            try:
                await asyncio.sleep(0)
                identifier = request.url.path.split("/")[-1]
                returned_id = "wrong" if identifier == "D-2" else identifier
                return httpx.Response(200, json={"id": returned_id, "state": "pending"})
            finally:
                active -= 1

        async with httpx.AsyncClient(base_url="http://hub.test", transport=httpx.MockTransport(handler)) as client:
            results = await batch_status(client, ["D-1", "D-2", "D-3", "D-4"], concurrency=2)
        self.assertEqual(peak, 2)
        self.assertEqual(results[1], {"id": "D-2", "status": "invalid_response"})

    async def test_per_request_timeout_releases_permit_for_the_next_lookup(self):
        released = asyncio.Event()

        async def handler(request):
            if request.url.path.endswith("slow"):
                try:
                    await asyncio.Event().wait()
                finally:
                    released.set()
            return httpx.Response(200, json={"id": "fast", "state": "ready"})

        async with httpx.AsyncClient(base_url="http://hub.test", transport=httpx.MockTransport(handler)) as client:
            results = await batch_status(client, ["slow", "fast"], concurrency=1, request_timeout=0.03)
        self.assertTrue(released.is_set())
        self.assertEqual([item["status"] for item in results], ["timeout", "found"])

    async def test_batch_deadline_cancels_active_work_and_does_not_start_queued_work(self):
        requested = []
        released = asyncio.Event()

        async def handler(request):
            requested.append(request.url.path)
            try:
                await asyncio.Event().wait()
            finally:
                released.set()

        async with httpx.AsyncClient(base_url="http://hub.test", transport=httpx.MockTransport(handler)) as client:
            with self.assertRaises(asyncio.TimeoutError):
                await batch_status(client, ["slow", "queued"], concurrency=1, batch_timeout=0.03)
        self.assertTrue(released.is_set())
        self.assertEqual(requested, ["/documents/slow"])

    async def test_unexpected_error_does_not_leave_sibling_running(self):
        started = asyncio.Event()
        released = asyncio.Event()

        async def handler(request):
            if request.url.path.endswith("fault"):
                await started.wait()
                raise RuntimeError("Simulated unexpected failure")
            started.set()
            try:
                await asyncio.Event().wait()
            finally:
                released.set()

        async with httpx.AsyncClient(base_url="http://hub.test", transport=httpx.MockTransport(handler)) as client:
            with self.assertRaisesRegex(RuntimeError, "unexpected failure"):
                await batch_status(client, ["slow", "fault"], concurrency=2)
        self.assertTrue(released.is_set())
