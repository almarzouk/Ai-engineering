import asyncio

async def main():
    released = asyncio.Event()
    stalled = asyncio.Event()

    async def wait_on_source():
        try:
            await stalled.wait()
        finally:
            released.set()

    try:
        await asyncio.wait_for(wait_on_source(), timeout=0.01)
    except asyncio.TimeoutError:
        assert released.is_set()
        print("timeout released")
    else:
        raise AssertionError("Expected the stalled task to time out")

if __name__ == "__main__":
    asyncio.run(main())
