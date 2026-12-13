import asyncio

async def main():
    limiter = asyncio.Semaphore(2)
    active = peak = 0

    async def lookup(identifier):
        nonlocal active, peak
        async with limiter:
            active += 1
            peak = max(peak, active)
            try:
                await asyncio.sleep(0)
                return identifier
            finally:
                active -= 1

    results = await asyncio.gather(*(lookup(i) for i in range(4)))
    assert results == [0, 1, 2, 3] and active == 0
    print(len(results), peak)

if __name__ == "__main__":
    asyncio.run(main())
