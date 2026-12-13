from io import StringIO
import json
import logging

class EventFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps({"event": record.getMessage(), "outcome": record.outcome})

if __name__ == "__main__":
    output = StringIO()
    handler = logging.StreamHandler(output)
    handler.setFormatter(EventFormatter())
    logger = logging.Logger("invoice", level=logging.INFO)
    logger.addHandler(handler)
    logger.info("invoice.checked", extra={"outcome": "invalid", "raw": "private value"})

    rendered = output.getvalue()
    data = json.loads(rendered)
    assert set(data) == {"event", "outcome"} and "private value" not in rendered
    print(data["event"], data["outcome"])
