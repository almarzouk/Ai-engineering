from hashlib import sha256

def run_metadata(version: str, prompt: str, model: str) -> dict:
    return {"version": version, "digest": sha256(prompt.encode("utf-8")).hexdigest(), "model": model}

if __name__ == "__main__":
    old = run_metadata("v1", "Answer order questions.", "classroom")
    current = run_metadata("v2", "Answer only when an order is known.", "classroom")
    assert old["digest"] != current["digest"]
    print(current["version"], "changed")
