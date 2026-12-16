from collections import Counter, defaultdict, deque

LIMITS = {  # example values; tune them from your own traffic and budget
    "max_input_chars": 2000, "max_output_tokens": 300,
    "requests_per_minute": 3, "tenant_daily_tokens": 1900, "alert_after_rejections": 3,
}


class Guard:
    def __init__(self, clock, limits=LIMITS):
        self.clock, self.limits = clock, limits
        self.recent = defaultdict(deque)  # user -> request times in the last minute
        self.spent = Counter()  # (tenant, day) -> estimated tokens
        self.rejected = Counter()  # user -> rejected requests

    def check(self, request: dict):
        if not request.get("user"):
            return 401, "authenticate before any model call"
        status, reason = self._limits(request)
        if status != 200:
            self.rejected[request["user"]] += 1
            if self.rejected[request["user"]] == self.limits["alert_after_rejections"]:
                reason += " | ALERT: repeated rejections"
        return status, reason

    def _limits(self, request: dict):
        limits, now = self.limits, self.clock()
        if len(request["text"]) > limits["max_input_chars"]:
            return 413, "input too large"
        window = self.recent[request["user"]]
        while window and now - window[0] >= 60:
            window.popleft()
        if len(window) >= limits["requests_per_minute"]:
            return 429, f"user rate limit, retry in {60 - (now - window[0])}s"
        max_output = min(request.get("max_output", limits["max_output_tokens"]), limits["max_output_tokens"])
        cost = len(request["text"]) // 4 + max_output  # rough upper estimate before the call
        key = (request["tenant"], now // 86400)
        if self.spent[key] + cost > limits["tenant_daily_tokens"]:
            return 429, "tenant daily token budget reached"
        window.append(now)
        self.spent[key] += cost
        return 200, f"ok max_output={max_output} est={cost} tenant_used={self.spent[key]}"


class FakeClock:
    now = 0

    def __call__(self):
        return self.now


if __name__ == "__main__":
    clock = FakeClock()
    guard = Guard(clock)
    short, huge = "Where is my order INV-204?" * 4, "x" * 5000
    traffic = [
        (0, "sara", "acme", short, 200), (1, "bot", "acme", short, 4000), (2, "bot", "acme", short, 300),
        (3, "bot", "acme", short, 300), (4, "bot", "acme", short, 300), (5, "bot", "acme", huge, 300),
        (6, "", "acme", short, 300), (7, "bot", "acme", short, 300), (30, "sara", "acme", short, 200),
        (61, "bot", "acme", short, 300), (62, "sara", "acme", short, 200), (63, "lina", "globex", short, 200),
    ]
    for t, user, tenant, text, max_output in traffic:
        clock.now = t
        request = {"user": user, "tenant": tenant, "text": text, "max_output": max_output}
        status, reason = guard.check(request)
        print(f"t={t:<3} {user or '-':<5} {tenant:<7} {status} {reason}")
