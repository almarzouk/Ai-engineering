from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
import httpx

@asynccontextmanager
async def lifespan(app):
    transport = httpx.MockTransport(lambda request: httpx.Response(200, json={"status": "ready"}))
    async with httpx.AsyncClient(base_url="https://provider.test", transport=transport) as client:
        app.state.provider = client
        yield

app = FastAPI(lifespan=lifespan)

@app.get("/provider-status")
async def provider_status(request: Request):
    reply = await request.app.state.provider.get("/state")
    reply.raise_for_status()
    return reply.json()

if __name__ == "__main__":
    with TestClient(app) as test:
        result = test.get("/provider-status").json()
        provider = app.state.provider
        assert not provider.is_closed
    assert provider.is_closed
    print(result["status"], "closed")
