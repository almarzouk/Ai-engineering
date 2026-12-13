def live() -> tuple[int, str]:
    return 200, "alive"

def ready(check_storage) -> tuple[int, str]:
    try:
        check_storage()
    except OSError:
        return 503, "not_ready"
    return 200, "ready"

if __name__ == "__main__":
    def unavailable():
        raise OSError("Temporary storage outage")

    assert ready(unavailable)[1] == "not_ready"
    print(live()[0], ready(unavailable)[0], ready(lambda: None)[0])
