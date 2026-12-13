def changes(baseline, candidate):
    if not baseline or baseline.keys() != candidate.keys():
        raise ValueError("Both runs need the same nonempty case set")
    return {
        "improved": sorted(key for key in baseline if not baseline[key] and candidate[key]),
        "regressed": sorted(key for key in baseline if baseline[key] and not candidate[key]),
    }

if __name__ == "__main__":
    old = {"Q-1": False, "Q-2": True, "Q-3": True}
    new = {"Q-1": True, "Q-2": False, "Q-3": True}
    result = changes(old, new)
    assert sum(old.values()) == sum(new.values())
    print("improved", *result["improved"], "regressed", *result["regressed"])
