import math
import random

A = "0111111000111011011111001111100111011000"  # 1 = the item passed, same 40 items for both systems
B = "1111011011111111111011101111111111011101"
Z = 1.96  # 95% two-sided, normal approximation


def wilson(passed: int, total: int, z: float = Z) -> tuple:
    p = passed / total
    scale = 1 + z * z / total
    centre = (p + z * z / (2 * total)) / scale
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / scale
    return centre - half, centre + half


def paired_bootstrap(a: list, b: list, resamples: int = 10000, seed: int = 42) -> tuple:
    rng = random.Random(seed)  # fixed seed, only .random() is used
    n = len(a)
    diffs = []
    for _ in range(resamples):
        picks = [int(rng.random() * n) for _ in range(n)]  # resample ITEMS, keep each item's pair
        diffs.append(sum(b[i] - a[i] for i in picks) / n)
    diffs.sort()
    return diffs[int(0.025 * resamples)], diffs[int(0.975 * resamples) - 1]


def half_width(interval: tuple) -> float:
    return (interval[1] - interval[0]) / 2


def decide(low: float, high: float) -> str:
    if low > 0:
        return "B is better"
    return "A is better" if high < 0 else "no clear difference"


if __name__ == "__main__":
    a, b = [int(c) for c in A], [int(c) for c in B]
    for name, v in (("A", a), ("B", b)):
        low, high = wilson(sum(v), len(v))
        print(f"{name}: {sum(v)}/{len(v)} = {sum(v) / len(v):.3f}  Wilson 95% [{low:.3f}, {high:.3f}]")
    only_a = sum(x > y for x, y in zip(a, b))
    only_b = sum(y > x for x, y in zip(a, b))
    diff = (sum(b) - sum(a)) / len(a)
    se = math.sqrt(only_a + only_b - (only_b - only_a) ** 2 / len(a)) / len(a)
    print(f"only A passed {only_a}, only B passed {only_b}, difference {diff:+.3f}")
    print(f"paired normal check [{diff - Z * se:.3f}, {diff + Z * se:.3f}]")
    low, high = paired_bootstrap(a, b)
    print(f"paired bootstrap 95% [{low:.3f}, {high:.3f}] -> {decide(low, high)}")
    print(f"same pass rate 0.65: half-width {half_width(wilson(26, 40)):.3f} with 40 items,"
          f" {half_width(wilson(260, 400)):.3f} with 400")
