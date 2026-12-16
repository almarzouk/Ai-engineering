"""Local support assistant lab with an injectable, read-only order tool."""
from contextlib import ExitStack, asynccontextmanager
import json
import os
from pathlib import Path
import re
from typing import Literal, Optional

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse

from provider import ProviderUnavailable, ResponsesProvider
from pydantic import BaseModel, ConfigDict, Field

DATA = Path(__file__).resolve().parents[2] / "datasets" / "customer-support" / "fixtures.json"
ORDER_ID = r"^[A-Z]-[0-9]{1,6}$"


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=400)


class OrderArguments(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    order_id: str = Field(pattern=ORDER_ID)


class Answer(BaseModel):
    status: Literal["answered", "insufficient_evidence"]
    order_id: Optional[str] = None
    order_status: Optional[Literal["ready", "pending"]] = None


def local_planner(question: str):
    match = re.fullmatch(r"status ([A-Z]-[0-9]{1,6})", question.strip(), flags=re.IGNORECASE)
    return ("order_status", {"order_id": match[1].upper()}) if match else None


def resolve(action, orders, account: str) -> Answer:
    if not isinstance(action, tuple) or len(action) != 2 or action[0] != "order_status":
        return Answer(status="insufficient_evidence")
    try:
        args = OrderArguments.model_validate(action[1])
    except ValueError:
        return Answer(status="insufficient_evidence")
    status = orders.get((account, args.order_id))
    if status not in {"ready", "pending"}:
        return Answer(status="insufficient_evidence")
    return Answer(status="answered", order_id=args.order_id, order_status=status)


def create_app(account: str = "demo-office", *, planner=local_planner, provider=None) -> FastAPI:
    live = os.environ.get("SUPPORT_PROVIDER") == "openai" and provider is None
    @asynccontextmanager
    async def lifespan(app):
        fixture = json.loads(DATA.read_text(encoding="utf-8"))
        app.state.orders = {(row["account"], row["id"]): row["status"] for row in fixture["orders"]}
        with ExitStack() as stack:
            app.state.provider = provider
            if live:
                key = os.environ.get("OPENAI_API_KEY", "").strip()
                model = os.environ.get("SUPPORT_MODEL", "").strip()
                if not key or not model:
                    raise ValueError("Set OPENAI_API_KEY and SUPPORT_MODEL")
                client = stack.enter_context(httpx.Client(
                    base_url="https://api.openai.com/v1/",
                    headers={"Authorization": f"Bearer {key}"},
                    timeout=httpx.Timeout(15, connect=3),
                ))
                app.state.provider = ResponsesProvider(client, model)
            yield

    app = FastAPI(title="Customer Support Assistant Lab", lifespan=lifespan)

    def lookup(question: Question) -> Answer:
        def dispatch(action):
            return resolve(action, app.state.orders, account)

        if app.state.provider is None:
            return dispatch(planner(question.text))
        return app.state.provider.answer(question.text, dispatch, Answer(status="insufficient_evidence"))

    @app.post("/ask", response_model=Answer, response_model_exclude_none=True)
    def ask(question: Question) -> Answer:
        try:
            return lookup(question)
        except ProviderUnavailable:
            raise HTTPException(503, "Support provider unavailable") from None

    @app.post("/ask/stream")
    def ask_stream(question: Question):
        def frames():
            yield 'event: started\ndata: {}\n\n'
            try:
                result = lookup(question)
            except ProviderUnavailable:
                yield 'event: failed\ndata: {"status":"provider_unavailable"}\n\n'
                return
            yield f'event: completed\ndata: {result.model_dump_json(exclude_none=True)}\n\n'

        return StreamingResponse(frames(), media_type="text/event-stream")

    return app
