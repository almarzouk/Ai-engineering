from unittest.mock import create_autospec

def fetch_document(identifier, *, timeout):
    raise AssertionError("Real network code is intentionally excluded from this lab")

def status_for(identifier, fetch):
    try:
        return fetch(identifier, timeout=1.5)
    except TimeoutError:
        return "unavailable"

if __name__ == "__main__":
    fetch = create_autospec(fetch_document, return_value="ready")
    status = status_for("D-1", fetch)
    fetch.assert_called_once_with("D-1", timeout=1.5)
    fetch.side_effect = TimeoutError
    timed_out = status_for("D-2", fetch)
    assert fetch.call_count == 2
    print(status, timed_out)
