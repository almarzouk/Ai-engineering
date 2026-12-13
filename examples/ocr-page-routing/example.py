def route_page(text: str, *, has_images: bool, minimum: int = 12) -> str:
    if minimum < 1:
        raise ValueError("Text threshold must be positive")
    characters = sum(char.isalnum() for char in text)
    if characters >= minimum:
        return "native"
    if has_images:
        return "ocr_candidate"
    return "review"

if __name__ == "__main__":
    assert route_page("  \n", has_images=False) == "review"
    assert route_page("A", has_images=True) == "ocr_candidate"
    assert route_page("Invoice 123456789", has_images=True) == "native"
    print(
        route_page("Full return policy", has_images=False),
        route_page("", has_images=True),
        route_page("", has_images=False),
    )
