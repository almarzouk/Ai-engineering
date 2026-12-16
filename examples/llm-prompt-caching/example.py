import hashlib
import json

MIN_CACHED_PREFIX = 1024  # example value; the real minimum depends on the provider and model
INSTRUCTIONS = ("instructions", "You answer questions about shop policies. Cite the policy id.", 1200)
POLICIES = ("policies", json.dumps({"returns": "14 days", "shipping": "2 days"}, sort_keys=True), 2400)


def build_blocks(layout: str, now: str, question: str) -> list:
    timestamp = ("timestamp", f"Current time: {now}", 12)
    user = ("question", question, 40)
    if layout == "timestamp first":
        return [timestamp, INSTRUCTIONS, POLICIES, user]
    return [INSTRUCTIONS, POLICIES, timestamp, user]


class PrefixCache:
    """Remembers every block-boundary prefix it has seen, keyed by a hash of the exact bytes."""

    def __init__(self):
        self.seen = set()

    def process(self, blocks: list):
        digest, total, cached, keys = hashlib.sha256(), 0, 0, []
        for _name, text, tokens in blocks:
            digest.update(text.encode("utf-8") + b"\x00")
            total += tokens
            keys.append((digest.hexdigest(), total))
        for key, prefix_tokens in keys:
            if key in self.seen and prefix_tokens >= MIN_CACHED_PREFIX:
                cached = prefix_tokens
        self.seen.update(key for key, prefix_tokens in keys if prefix_tokens >= MIN_CACHED_PREFIX)
        return cached, total - cached


if __name__ == "__main__":
    requests = [
        ("2026-12-16T09:00:01", "Can I return opened headphones?"),
        ("2026-12-16T09:00:07", "How long does shipping take?"),
        ("2026-12-16T09:00:12", "Do you refund the shipping fee?"),
    ]
    print(f"{'layout':<16} {'request':>7} {'cached':>7} {'uncached':>8}")
    for layout in ("timestamp first", "timestamp last"):
        cache, cached_total, all_total = PrefixCache(), 0, 0
        for number, (now, question) in enumerate(requests, 1):
            cached, uncached = cache.process(build_blocks(layout, now, question))
            cached_total, all_total = cached_total + cached, all_total + cached + uncached
            print(f"{layout:<16} {number:>7} {cached:>7} {uncached:>8}")
        print(f"{layout:<16} hit rate {cached_total / all_total:.0%}")
