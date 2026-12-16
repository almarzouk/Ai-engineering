def verify_split(development: list[dict], holdout: list[dict]) -> None:
    if not development or not holdout:
        raise ValueError("Both splits need examples")
    dev_sources = {item["source_group"] for item in development}
    held_sources = {item["source_group"] for item in holdout}
    if dev_sources & held_sources:
        raise ValueError("A source group appears in both splits")

if __name__ == "__main__":
    development = [{"id": "Q-1", "source_group": "returns-v1"}]
    verify_split(development, [{"id": "Q-2", "source_group": "billing"}])
    try:
        verify_split(development, [{"id": "Q-3", "source_group": "returns-v1"}])
    except ValueError:
        pass
    else:
        raise AssertionError("Source leakage accepted")
    print("disjoint")
