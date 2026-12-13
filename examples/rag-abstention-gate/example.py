from math import isfinite

def pick_candidate(hits: list[dict], maximum_distance: float) -> dict:
    if not isfinite(maximum_distance) or not 0 <= maximum_distance <= 2:
        raise ValueError("Invalid cosine distance limit")
    if hits:
        first = hits[0]
        if isfinite(first["distance"]) and 0 <= first["distance"] <= maximum_distance:
            return {"status": "answered", "chunk_id": first["chunk_id"]}
    return {"status": "insufficient_evidence"}

if __name__ == "__main__":
    match = pick_candidate([{"chunk_id": "P-2", "distance": 0.29}], 0.3)
    weak = pick_candidate([{"chunk_id": "P-7", "distance": 0.8}], 0.3)
    assert match["chunk_id"] == "P-2"
    assert not pick_candidate([], 0.3).get("chunk_id")
    print(match["status"], weak["status"])
