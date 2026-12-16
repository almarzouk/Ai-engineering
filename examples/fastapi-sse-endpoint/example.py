import asyncio
import json

from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse
from fastapi.testclient import TestClient

app = FastAPI()
CHUNKS = ["Your ", "refund ", "was ", "issued."]


def frame(data: str, event: str = "") -> str:
    prefix = "event: %s\n" % event if event else ""
    return prefix + "".join("data: %s\n" % line for line in data.split("\n")) + "\n"


async def generate(request: Request):
    for chunk in CHUNKS:
        if await request.is_disconnected():
            return
        yield frame(json.dumps({"text": chunk}))
        await asyncio.sleep(0)
    yield frame("[DONE]", event="done")


@app.get("/answer")
async def answer(request: Request) -> StreamingResponse:
    return StreamingResponse(
        generate(request),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


def parse_events(lines):
    events, current = [], {"event": "message", "data": []}
    for line in lines:
        if line == "":
            if current["data"]:
                events.append((current["event"], "\n".join(current["data"])))
            current = {"event": "message", "data": []}
        elif line.startswith("event:"):
            current["event"] = line[6:].strip()
        elif line.startswith("data:"):
            current["data"].append(line[5:].lstrip())
    return events


if __name__ == "__main__":
    with TestClient(app) as client:
        with client.stream("GET", "/answer") as response:
            print(response.status_code, response.headers["content-type"])
            print("buffering:", response.headers["x-accel-buffering"])
            for event, data in parse_events(response.iter_lines()):
                print(event, data)
