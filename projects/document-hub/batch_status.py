"""Read document states concurrently without exceeding a local request budget."""
from argparse import ArgumentParser
import asyncio
import json
from math import isfinite
import re

import httpx

IDENTIFIER = re.compile(r"[a-zA-Z0-9_-]{1,64}")
MAX_IDS = 100


async def batch_status(
    client: httpx.AsyncClient,
    identifiers: list[str],
    *,
    concurrency: int = 4,
    request_timeout: float = 2,
    batch_timeout: float = 10,
) -> list[dict]:
    if not 1 <= concurrency <= 20 or not 1 <= len(identifiers) <= MAX_IDS:
        raise ValueError(f"Expected up to {MAX_IDS} identifiers and concurrency between 1 and 20")
    if any(IDENTIFIER.fullmatch(identifier) is None for identifier in identifiers):
        raise ValueError("Invalid document identifier")
    if not all(isfinite(value) and value > 0 for value in (request_timeout, batch_timeout)):
        raise ValueError("Timeouts must be finite and positive")

    permits = asyncio.Semaphore(concurrency)

    async def lookup(identifier: str) -> dict:
        item = {"id": identifier}
        async with permits:
            try:
                reply = await asyncio.wait_for(
                    client.get(f"/documents/{identifier}"), timeout=request_timeout,
                )
            except (asyncio.TimeoutError, httpx.TimeoutException):
                return {**item, "status": "timeout"}
            except httpx.RequestError:
                return {**item, "status": "transport_error"}
        if reply.status_code == 404:
            return {**item, "status": "missing"}
        if reply.status_code != 200:
            return {**item, "status": "http_error", "http_status": reply.status_code}
        try:
            body = reply.json()
        except ValueError:
            return {**item, "status": "invalid_response"}
        if not isinstance(body, dict) or body.get("id") != identifier or not isinstance(body.get("state"), str):
            return {**item, "status": "invalid_response"}
        return {**item, "status": "found", "state": body["state"]}

    tasks = [asyncio.create_task(lookup(identifier)) for identifier in identifiers]
    try:
        return await asyncio.wait_for(asyncio.gather(*tasks), timeout=batch_timeout)
    finally:
        # A failing child may leave siblings running even after gather raises.
        pending = [task for task in tasks if not task.done()]
        for task in pending:
            task.cancel()
        if pending:
            await asyncio.gather(*pending, return_exceptions=True)


async def query(args) -> list[dict]:
    async with httpx.AsyncClient(base_url=args.base_url) as client:
        return await batch_status(
            client, args.identifiers, concurrency=args.concurrency,
            request_timeout=args.request_timeout, batch_timeout=args.batch_timeout,
        )


def main():
    parser = ArgumentParser()
    parser.add_argument("identifiers", nargs="+")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--concurrency", type=int, default=4)
    parser.add_argument("--request-timeout", type=float, default=2)
    parser.add_argument("--batch-timeout", type=float, default=10)
    args = parser.parse_args()
    try:
        results = asyncio.run(query(args))
    except asyncio.TimeoutError:
        parser.exit(2, "Document lookup batch exceeded its deadline\n")
    except (ValueError, httpx.HTTPError) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
