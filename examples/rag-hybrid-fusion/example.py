from collections import defaultdict

def fuse(rankings: list[list[str]], constant: int = 60) -> list[str]:
    if constant <= 0:
        raise ValueError("Expected a positive rank constant")
    scores = defaultdict(float)
    for ranking in rankings:
        for rank, identifier in enumerate(dict.fromkeys(ranking), start=1):
            scores[identifier] += 1 / (constant + rank)
    return sorted(scores, key=lambda identifier: (-scores[identifier], identifier))

if __name__ == "__main__":
    result = fuse([["lexical", "shared"], ["semantic", "shared"]])
    assert result == ["shared", "lexical", "semantic"]
    assert fuse([["B", "B", "A"]]) == ["B", "A"]
    print(" ".join(result))
