"""Small operational endpoints for the document API lab."""
from collections import defaultdict
from contextlib import closing
import json
import logging
from pathlib import Path
import sqlite3
from threading import Lock
from time import perf_counter

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, PlainTextResponse

LOGGER = logging.getLogger("uvicorn.error.document_hub.requests")
OPERATIONS = {"register", "lookup"}


class RequestMetrics:
    def __init__(self):
        self.lock = Lock()
        self.totals = defaultdict(lambda: (0, 0.0))

    def observe(self, operation: str, status_class: str, duration: float) -> None:
        key = operation, status_class
        with self.lock:
            count, elapsed = self.totals[key]
            self.totals[key] = count + 1, elapsed + duration

    def exposition(self) -> str:
        # Keep Prometheus metadata together with each metric's samples.
        with self.lock:
            samples = sorted(self.totals.items())
        lines = []
        for metric, documentation, kind, value_index in [
            ("hub_requests_total", "Document API requests.", "counter", 0),
            ("hub_request_duration_seconds_total", "Total document API request duration.", "counter", 1),
        ]:
            lines.extend([f"# HELP {metric} {documentation}", f"# TYPE {metric} {kind}"])
            for (operation, status_class), value in samples:
                labels = f'operation="{operation}",status_class="{status_class}"'
                lines.append(f"{metric}{{{labels}}} {value[value_index]}")
        return "\n".join(lines) + "\n"


def install_operations(app: FastAPI, database: Path, version: int, timeout: int) -> None:
    metrics = RequestMetrics()
    db_uri = f"{database.resolve().as_uri()}?mode=ro"

    @app.middleware("http")
    async def observe_request(request: Request, call_next):
        start = perf_counter()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            operation = getattr(request.scope.get("route"), "name", None)
            if operation in OPERATIONS:
                elapsed = perf_counter() - start
                status_class = f"{status // 100}xx"
                metrics.observe(operation, status_class, elapsed)
                LOGGER.info(json.dumps({
                    "operation": operation, "status_class": status_class,
                    "duration_seconds": round(elapsed, 6),
                }))

    @app.get("/health/live")
    def liveness():
        return {"status": "alive"}

    @app.get("/health/ready")
    def readiness():
        try:
            with closing(sqlite3.connect(db_uri, uri=True, timeout=timeout)) as connection:
                current_version, = connection.execute("PRAGMA user_version").fetchone()
                if current_version != version:
                    return JSONResponse({"status": "not_ready"}, status_code=503)
                connection.execute("SELECT id FROM documents LIMIT 0")
        except sqlite3.Error:
            return JSONResponse({"status": "not_ready"}, status_code=503)
        return {"status": "ready"}

    @app.get("/metrics")
    def prometheus_metrics():
        return PlainTextResponse(metrics.exposition(), media_type="text/plain; version=0.0.4")
