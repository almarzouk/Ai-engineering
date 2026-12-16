import math

# Hand-made 3-dimensional vectors. Read the axes as (money, delivery, account).
# A real embedding model produces these numbers itself, with hundreds or thousands of dimensions.
ARTICLES = {
    "How do I get a refund for my order?": [0.9, 0.2, 0.1],
    "Where is my parcel right now?": [0.1, 0.9, 0.0],
    "Can I change the delivery address of my order?": [0.1, 0.8, 0.3],
    "I forgot the password to my account": [0.0, 0.1, 0.9],
}
QUERY = ("I want my money back", [0.8, 0.1, 0.2])
STOP_WORDS = {"i", "my", "a", "the", "to", "of", "for", "is", "do", "can", "how", "where", "want"}


def cosine(a: list, b: list) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


def keywords(text: str) -> set:
    return {word.strip("?.,").lower() for word in text.split()} - STOP_WORDS


def keyword_overlap(query: str, text: str) -> int:
    return len(keywords(query) & keywords(text))


def rank(query_vector: list) -> list:
    scored = [(cosine(query_vector, vector), text) for text, vector in ARTICLES.items()]
    return sorted(scored, reverse=True)


if __name__ == "__main__":
    query_text, query_vector = QUERY
    print(f"query: {query_text}")
    print("cosine  shared words  article")
    for score, text in rank(query_vector):
        print(f"{score:6.3f}  {keyword_overlap(query_text, text):>12}  {text}")
    parcel = ARTICLES["Where is my parcel right now?"]
    address = ARTICLES["Can I change the delivery address of my order?"]
    print(f"parcel vs address: {cosine(parcel, address):.3f}")
