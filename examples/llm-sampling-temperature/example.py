import math
import random

# Example scores (logits) a model might give after "Your refund has been".
LOGITS = {"approved": 2.0, "processed": 1.5, "sent": 0.5, "cancelled": -1.0}


def softmax(logits: dict, temperature: float) -> dict:
    scaled = {token: score / temperature for token, score in logits.items()}
    top = max(scaled.values())
    exps = {token: math.exp(value - top) for token, value in scaled.items()}
    total = sum(exps.values())
    return {token: value / total for token, value in exps.items()}


def top_p(probs: dict, p: float) -> dict:
    """Keep the smallest set of most likely tokens whose mass reaches p, then renormalise."""
    kept, mass = {}, 0.0
    for token, prob in sorted(probs.items(), key=lambda item: -item[1]):
        kept[token] = prob
        mass += prob
        if mass >= p:
            break
    return {token: prob / mass for token, prob in kept.items()}


def sample(probs: dict, rng: random.Random) -> str:
    point, cumulative = rng.random(), 0.0
    for token, prob in probs.items():
        cumulative += prob
        if point < cumulative:
            return token
    return token  # guards against rounding when point is close to 1


def show(probs: dict) -> str:
    return "  ".join(f"{token}={prob:.2f}" for token, prob in probs.items())


if __name__ == "__main__":
    for temperature in (0.5, 1.0, 2.0):
        print(f"T={temperature}: {show(softmax(LOGITS, temperature))}")
    nucleus = top_p(softmax(LOGITS, 1.0), 0.9)
    print(f"top-p 0.9: {show(nucleus)}")
    for seed in (1, 2):
        rng = random.Random(seed)
        draws = [sample(softmax(LOGITS, 1.0), rng) for _ in range(5)]
        print(f"seed {seed}, T=1.0: {' '.join(draws)}")
    rng = random.Random(1)
    print("seed 1, T=0.2:", " ".join(sample(softmax(LOGITS, 0.2), rng) for _ in range(5)))
