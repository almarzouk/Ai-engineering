import asyncio

async def read_status(events):
    events.append("started")
    await asyncio.sleep(0)
    events.append("finished")
    return "ready"

async def main():
    events = []
    waiting = read_status(events)
    assert events == []
    status = await waiting
    print(*events, status)

if __name__ == "__main__":
    asyncio.run(main())
