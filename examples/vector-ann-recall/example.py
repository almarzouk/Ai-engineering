import random

DIM, CLUSTERS, LISTS, K = 8, 8, 8, 10


def make_data(rng: random.Random, count: int = 400) -> list:
    centers = [[rng.uniform(-3, 3) for _ in range(DIM)] for _ in range(CLUSTERS)]
    return [[x + rng.gauss(0, 1.3) for x in rng.choice(centers)] for _ in range(count)]


def dist(a: list, b: list) -> float:
    return sum((x - y) ** 2 for x, y in zip(a, b))


def exact_top_k(vectors: list, query: list, k: int) -> list:
    return sorted(range(len(vectors)), key=lambda i: (dist(vectors[i], query), i))[:k]


def build_ivf(vectors: list, rng: random.Random, rounds: int = 10) -> tuple:
    centroids = [list(vectors[i]) for i in rng.sample(range(len(vectors)), LISTS)]
    for _ in range(rounds):
        members = assign(vectors, centroids)
        for c, ids in enumerate(members):
            if ids:
                centroids[c] = [sum(vectors[i][d] for i in ids) / len(ids) for d in range(DIM)]
    return centroids, assign(vectors, centroids)


def assign(vectors: list, centroids: list) -> list:
    members = [[] for _ in centroids]
    for i, vector in enumerate(vectors):
        members[min(range(len(centroids)), key=lambda c: dist(vector, centroids[c]))].append(i)
    return members


def ivf_top_k(vectors: list, index: tuple, query: list, k: int, probes: int) -> tuple:
    centroids, members = index
    nearest = sorted(range(len(centroids)), key=lambda c: dist(query, centroids[c]))[:probes]
    candidates = [i for c in nearest for i in members[c]]
    ranked = sorted(candidates, key=lambda i: (dist(vectors[i], query), i))
    return ranked[:k], len(candidates)


if __name__ == "__main__":
    rng = random.Random(42)
    vectors = make_data(rng)
    index = build_ivf(vectors, rng)
    queries = [[x + rng.gauss(0, 0.5) for x in rng.choice(vectors)] for _ in range(40)]
    truth = [exact_top_k(vectors, q, K) for q in queries]
    print(f"vectors {len(vectors)}, lists {LISTS}, exact search scans 100% of them")
    for probes in (1, 2, 4):
        hits = scanned = 0
        for q, expected in zip(queries, truth):
            found, count = ivf_top_k(vectors, index, q, K, probes)
            hits += len(set(found) & set(expected))
            scanned += count
        print(f"probes {probes}: recall@{K} {hits / (K * len(queries)):.2f}, scanned {scanned / (len(vectors) * len(queries)):.0%}")
