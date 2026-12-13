from typing import Optional

def retry_at(now: int, attempts: int, *, maximum: int = 3) -> Optional[int]:
    if not 1 <= attempts <= maximum:
        raise ValueError("Invalid attempt count")
    if attempts == maximum:
        return None
    return now + min(30, 2 ** min(attempts, 5))

if __name__ == "__main__":
    assert retry_at(100, 5, maximum=8) == 130
    assert retry_at(100, 3) is None
    print(retry_at(100, 1), retry_at(100, 2), "terminal")
