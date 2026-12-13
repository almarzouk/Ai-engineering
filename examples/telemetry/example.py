from time import perf_counter

def observation(start: float, success: bool) -> dict:
    return {
        "operation": "retrieval",
        "duration_ms": round((perf_counter() - start) * 1000),
        "status": "ok" if success else "failed",
    }

event = observation(perf_counter(), True)
assert event["duration_ms"] >= 0
print(event["operation"])
