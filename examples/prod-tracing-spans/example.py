import hashlib
from contextlib import contextmanager


class FakeClock:
    now_ms = 0

    def advance(self, ms):
        self.now_ms += ms


class Tracer:
    def __init__(self, clock, sample_percent=100):
        self.clock, self.sample_percent = clock, sample_percent
        self.spans, self._stack, self._traces, self._ids = [], [], 0, 0

    def _sampled(self, trace_id):
        return int(hashlib.sha256(trace_id.encode()).hexdigest(), 16) % 100 < self.sample_percent

    @contextmanager
    def span(self, name, **attributes):
        parent = self._stack[-1] if self._stack else None
        if parent is None:
            self._traces += 1
            trace_id = f"t{self._traces}"
        else:
            trace_id = parent["trace_id"]
        self._ids += 1
        sampled = self._sampled(trace_id) if parent is None else parent["sampled"]
        rec = {"trace_id": trace_id, "span_id": f"s{self._ids}", "name": name, "sampled": sampled,
               "parent_id": parent["span_id"] if parent else None,
               "start": self.clock.now_ms, "attributes": dict(attributes), "status": "ok"}
        self._stack.append(rec)
        try:
            yield rec["attributes"]
        except Exception as exc:
            rec["status"] = "error"
            rec["attributes"]["error.type"] = type(exc).__name__
            raise
        finally:
            self._stack.pop()
            rec["duration_ms"] = self.clock.now_ms - rec["start"]
            if sampled:
                self.spans.append(rec)


def answer(tracer, clock, question, fail=False):
    with tracer.span("request", **{"app.route": "/ask"}):
        with tracer.span("retrieve") as a:
            clock.advance(40)
            a["app.documents.count"] = 3
        with tracer.span("chat example-model") as a:
            a.update({"gen_ai.operation.name": "chat", "gen_ai.provider.name": "example-provider",
                      "gen_ai.request.model": "example-model", "gen_ai.prompt.name": "support-answer",
                      "gen_ai.prompt.version": "v2"})
            clock.advance(900)
            if fail:
                raise TimeoutError("provider timed out")
            a.update({"gen_ai.usage.input_tokens": 850, "gen_ai.usage.output_tokens": 120,
                      "gen_ai.response.finish_reasons": ["stop"]})
        with tracer.span("validate") as a:
            clock.advance(5)
            a["app.validation.passed"] = True


def print_tree(spans, trace_id, parent=None, depth=0):
    for s in sorted(spans, key=lambda s: s["start"]):
        if s["trace_id"] == trace_id and s["parent_id"] == parent:
            print(f"{'  ' * depth}{s['name']} {s['duration_ms']} ms {s['status']}")
            print_tree(spans, trace_id, s["span_id"], depth + 1)


if __name__ == "__main__":
    clock = FakeClock()
    tracer = Tracer(clock)
    answer(tracer, clock, "Where is invoice A-7?")
    print_tree(tracer.spans, "t1")
    print(*(f"{k}={v}" for k, v in next(s for s in tracer.spans if s["name"].startswith("chat"))["attributes"].items()), sep="\n")
    assert "A-7" not in repr(tracer.spans)
    try:
        answer(tracer, clock, "Refund?", fail=True)
    except TimeoutError:
        print([(s["name"], s["status"], s["attributes"].get("error.type")) for s in tracer.spans[-3:]])
    sampled = Tracer(FakeClock(), sample_percent=30)
    for _ in range(100):
        answer(sampled, sampled.clock, "q")
    print("kept traces:", len({s["trace_id"] for s in sampled.spans}), "of 100")
