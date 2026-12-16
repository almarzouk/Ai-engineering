import asyncio
from contextvars import ContextVar

request_id = ContextVar("request_id", default="none")

async def handle(identifier: str) -> str:
    token = request_id.set(identifier)
    try:
        await asyncio.sleep(0)
        return request_id.get()
    finally:
        request_id.reset(token)

async def main():
    results = await asyncio.gather(handle("R-1"), handle("R-2"))
    assert results == ["R-1", "R-2"]
    print(*results, request_id.get())

if __name__ == "__main__":
    asyncio.run(main())
