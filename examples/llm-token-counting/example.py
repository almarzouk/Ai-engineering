import tiktoken

def text_tokens(text: str) -> int:
    encoding = tiktoken.get_encoding("o200k_base")
    return len(encoding.encode_ordinary(text))

def fits(text: str, *, window: int, output: int, overhead: int = 0) -> bool:
    if min(window, output, overhead) < 0 or output + overhead > window:
        raise ValueError("Invalid token budget")
    return text_tokens(text) <= window - output - overhead

if __name__ == "__main__":
    text = "سياسة المرتجعات / Rücksendungen"
    count = text_tokens(text)
    assert count > 0
    assert fits(text, window=count + 20, output=16, overhead=4)
    assert not fits(text, window=count + 19, output=16, overhead=4)
    print("budget verified")
