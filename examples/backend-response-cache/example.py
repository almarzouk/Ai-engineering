import hashlib
import json
import threading
import time


def make_key(model: str, messages: list, params: dict, prompt_version: str) -> str:
    request = {"model": model, "messages": messages, "params": params, "prompt": prompt_version}
    canonical = json.dumps(request, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


class TTLCache:
    def __init__(self, ttl: int, clock):
        self.ttl, self.clock = ttl, clock
        self.entries, self.locks = {}, {}
        self.guard = threading.Lock()
        self.hits = self.misses = 0

    def _fresh(self, key):
        entry = self.entries.get(key)
        return entry[0] if entry and entry[1] > self.clock() else None

    def get_or_compute(self, key: str, compute):
        with self.guard:
            value = self._fresh(key)
            if value is not None:
                self.hits += 1
                return value
            lock = self.locks.setdefault(key, threading.Lock())
        with lock:
            with self.guard:
                value = self._fresh(key)
                if value is not None:
                    self.hits += 1
                    return value
            value = compute()
            with self.guard:
                self.entries[key] = (value, self.clock() + self.ttl)
                self.misses += 1
            return value


class SlowModel:
    def __init__(self):
        self.calls = 0

    def __call__(self):
        self.calls += 1
        time.sleep(0.05)
        return "Refunds take 5 days."


if __name__ == "__main__":
    now = [0]
    cache, model = TTLCache(ttl=60, clock=lambda: now[0]), SlowModel()
    messages = [{"role": "user", "content": "How long do refunds take?"}]
    key = make_key("m-1", messages, {"temperature": 0, "max_tokens": 50}, "p1")
    print(key == make_key("m-1", messages, {"max_tokens": 50, "temperature": 0}, "p1"))
    print(key == make_key("m-1", messages, {"temperature": 0, "max_tokens": 50}, "p2"))
    threads = [threading.Thread(target=cache.get_or_compute, args=(key, model)) for _ in range(5)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    print("calls", model.calls, "hits", cache.hits, "misses", cache.misses)
    now[0] = 61
    cache.get_or_compute(key, model)
    print("after ttl: calls", model.calls, "hits", cache.hits, "misses", cache.misses)
