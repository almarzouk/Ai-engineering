# A toy sub-word vocabulary. Real tokenizers learn tens of thousands of pieces from data,
# and most of that data is English, so English words get long pieces and Arabic gets short ones.
VOCAB = {
    "your", " refund", " has", " been", " approv", "ed", " invoice", ".",
    "تم", " ال", " استرد", "اد",
}
CONTEXT_WINDOW = 8000  # example value; read the real one from your model's documentation


def tokenize(text: str) -> list:
    """Greedy longest match: take the longest vocabulary piece, else one character."""
    tokens, position = [], 0
    longest = max(len(piece) for piece in VOCAB)
    while position < len(text):
        for size in range(longest, 0, -1):
            piece = text[position:position + size]
            if piece in VOCAB or size == 1:
                tokens.append(piece)
                position += len(piece)
                break
    return tokens


def fits(prompt_tokens: int, max_output_tokens: int, context_window: int) -> bool:
    """Input and output share one window, so reserve room for the answer."""
    return prompt_tokens + max_output_tokens <= context_window


if __name__ == "__main__":
    for text in ["your refund has been approved.", "تم استرداد المبلغ."]:
        tokens = tokenize(text)
        words = len(text.split())
        print(f"{len(tokens)} tokens, {words} words, {len(tokens) / words:.1f} per word: {'|'.join(tokens)}")
    for prompt, output in [(7000, 500), (7000, 1500)]:
        verdict = "fits" if fits(prompt, output, CONTEXT_WINDOW) else "too long"
        print(f"prompt {prompt} + output {output} in {CONTEXT_WINDOW}: {verdict}")
