def admit(counters: dict, tenant: str, now: int, limit: int, size: int) -> bool:
    if min(limit, size) <= 0:
        raise ValueError("Invalid request quota")
    window = now // size
    previous_window, used = counters.get(tenant, (window, 0))
    if previous_window != window:
        used = 0
    if used >= limit:
        return False
    counters[tenant] = (window, used + 1)
    return True

if __name__ == "__main__":
    counts = {}
    print(
        admit(counts, "office", 0, 1, 60),
        admit(counts, "office", 59, 1, 60),
        admit(counts, "warehouse", 59, 1, 60),
        admit(counts, "office", 60, 1, 60),
    )
