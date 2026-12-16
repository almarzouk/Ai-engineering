import random

NO_RETRY = {"credit_balance_exhausted"}  # a billing code named in the OpenAI docs


class FakeClock:
    now = 0.0

    def sleep(self, seconds):
        self.now += seconds


class TokenBucket:
    def __init__(self, clock, capacity, per_second):
        self.clock, self.capacity, self.per_second = clock, capacity, per_second
        self.tokens, self.stamp = float(capacity), clock.now

    def acquire(self, cost=1):
        while True:
            now = self.clock.now
            self.tokens = min(self.capacity, self.tokens + (now - self.stamp) * self.per_second)
            self.stamp = now
            if self.tokens >= cost:
                self.tokens -= cost
                return
            self.clock.sleep((cost - self.tokens) / self.per_second)


class RetryBudget:
    def __init__(self, ratio):
        self.ratio, self.requests, self.retries = ratio, 0, 0

    def allow(self):
        if self.retries + 1 > self.ratio * self.requests:
            return False
        self.retries += 1
        return True


def call(send, clock, bucket, budget, rng, log, max_attempts=4, base=1.0, cap=8.0):
    budget.requests += 1
    for attempt in range(1, max_attempts + 1):
        bucket.acquire()
        status, headers, body = send()
        log(f"t={clock.now:4.1f} attempt {attempt} -> {status}")
        if status < 400:
            return status
        retryable = status in (429, 503) and body.get("code") not in NO_RETRY
        if not retryable or attempt == max_attempts or not budget.allow():
            return status
        if "retry-after" in headers:
            delay = float(headers["retry-after"])
        else:
            delay = rng.uniform(0, min(cap, base * 2 ** (attempt - 1)))
        log(f"          wait {delay:.2f}s")
        clock.sleep(delay)


def scripted(*responses):
    items = iter(responses)
    return lambda: next(items)


def run(*responses, ratio=5, capacity=2, calls=1, log=print):
    clock, rng = FakeClock(), random.Random(7)
    bucket, budget, statuses = TokenBucket(clock, capacity, 1), RetryBudget(ratio), []
    for _ in range(calls):
        statuses.append(call(scripted(*responses), clock, bucket, budget, rng, log))
    return statuses


if __name__ == "__main__":
    ok, rate, down = (200, {}, {}), (429, {}, {}), (503, {}, {})
    print("-- burst of 4 on a bucket of 2")
    run(ok, calls=4)
    print("-- retry schedule")
    print("result", run((429, {"retry-after": "2"}, {}), rate, down, ok))
    print("-- billing 429 is not retried")
    print("result", run((429, {}, {"code": "credit_balance_exhausted"})))
    print("-- budget of 20 percent")
    results = run(down, ok, ratio=0.2, capacity=99, calls=10, log=lambda m: None)
    print(results.count(200), "of 10 recovered,", results.count(503), "failed fast")
