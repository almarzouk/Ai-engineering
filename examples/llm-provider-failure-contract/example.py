def ask(provider):
    try:
        return 200, provider()
    except TimeoutError:
        return 503, {"status": "provider_unavailable"}

if __name__ == "__main__":
    def slow():
        raise TimeoutError("private connection details")
    ok = ask(lambda: {"status": "insufficient_evidence"})
    failed = ask(slow)
    assert "private" not in repr(failed)
    print(ok[0], failed[0])
