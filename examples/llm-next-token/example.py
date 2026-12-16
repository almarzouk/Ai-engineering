from collections import Counter, defaultdict

CORPUS = [
    "your order has shipped .",
    "your order is delayed .",
    "your refund has been approved .",
    "your invoice is attached .",
    "the payment has been received .",
    "the account has been updated .",
]


def train(sentences: list) -> dict:
    """Count which word follows which word. This table is the whole 'model'."""
    table = defaultdict(Counter)
    for sentence in sentences:
        words = sentence.split()
        for current, following in zip(words, words[1:]):
            table[current][following] += 1
    return table


def next_word_probabilities(table: dict, word: str) -> list:
    counts = table[word]
    total = sum(counts.values())
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return [(candidate, count / total) for candidate, count in ranked]


def generate(table: dict, start: str, max_words: int = 8) -> str:
    words = [start]
    while words[-1] != "." and len(words) < max_words:
        options = next_word_probabilities(table, words[-1])
        if not options:
            break
        words.append(options[0][0])  # greedy: always take the most likely word
    return " ".join(words)


if __name__ == "__main__":
    table = train(CORPUS)
    for word in ["your", "has"]:
        print(f"after '{word}':")
        for candidate, probability in next_word_probabilities(table, word):
            print(f"  {candidate:<9} {probability:.2f}")
    sentence = generate(table, "your")
    print("generated:", sentence)
    print("in corpus:", sentence in CORPUS)
