class FakeClock:
    now = 0

    def advance(self, seconds):
        self.now += seconds


class Breaker:
    def __init__(self, clock, threshold=3, cooldown=30):
        self.clock, self.threshold, self.cooldown = clock, threshold, cooldown
        self.state, self.failures, self.opened_at, self.probing = "closed", 0, 0, False

    def _go(self, state):
        print(f"t={self.clock.now:3} breaker {self.state} -> {state}")
        self.state = state

    def allow(self) -> bool:
        if self.state == "open" and self.clock.now - self.opened_at >= self.cooldown:
            self._go("half_open")
        if self.state == "half_open":
            allowed, self.probing = not self.probing, True  # one trial call at a time
            return allowed
        return self.state == "closed"

    def record(self, ok: bool):
        self.probing = False
        if ok:
            self.failures = 0
            if self.state != "closed":
                self._go("closed")
        else:
            self.failures += 1
            if self.state == "half_open" or self.failures >= self.threshold:
                self.opened_at = self.clock.now
                self._go("open")


def answer(question, provider, breaker, cache):
    if breaker.allow():
        try:
            cache[question] = provider(question)
            breaker.record(True)
            return {"text": cache[question], "source": "primary", "degraded": False}
        except TimeoutError:
            breaker.record(False)
    if question in cache:
        return {"text": cache[question], "source": "cache", "degraded": True}
    return {"text": "Service is busy, try again later.", "source": "none", "degraded": True}


def always_down(question):
    raise TimeoutError("always failing")


if __name__ == "__main__":
    clock, outcomes, calls = FakeClock(), iter("ok fail fail fail fail ok ok".split()), []

    def provider(question):
        calls.append(question)
        if next(outcomes) == "fail":
            raise TimeoutError("provider timeout")
        return f"answer to {question}"

    breaker, cache = Breaker(clock), {}
    for question in ["q1", "q2", "q1", "q1", "q1", "q2", "q1", "q1", "q1", "q1", "q1"]:
        result = answer(question, provider, breaker, cache)
        print(f"t={clock.now:3} {question} -> {result['source']:7} degraded={result['degraded']}")
        clock.advance(10)
    print("provider calls:", len(calls), "of 11 requests")
    assert answer("q9", always_down, Breaker(FakeClock()), {})["degraded"]
