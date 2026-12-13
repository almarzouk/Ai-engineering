"""Local support assistant lab with an injectable, read-only order tool."""
from contextlib import asynccontextmanager
import json
from pathlib import Path
import re
from typing import Literal, Optional

from fastapi import FastAPI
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


def create_app(account: str = "demo-office", *, planner=local_planner) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app):
        fixture = json.loads(DATA.read_text(encoding="utf-8"))
        app.state.orders = {(row["account"], row["id"]): row["status"] for row in fixture["orders"]}
        yield

    app = FastAPI(title="Customer Support Assistant Lab", lifespan=lifespan)

    @app.post("/ask", response_model=Answer, response_model_exclude_none=True)
    def ask(question: Question) -> Answer:
        return resolve(planner(question.text), app.state.orders, account)

    return app
