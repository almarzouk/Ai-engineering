from itertools import islice
from typing import Iterable, Iterator

def batches(rows: Iterable[str], size: int) -> Iterator[tuple[str, ...]]:
    if size < 1:
        raise ValueError("Batch size must be positive")
    source = iter(rows)
    while True:
        batch = tuple(islice(source, size))
        if not batch:
            return
        yield batch

if __name__ == "__main__":
    consumed = []
    def records():
        for value in ("A", "B", "C"):
            consumed.append(value)
            yield value

    stream = batches(records(), 2)
    assert consumed == []
    first = next(stream)
    assert consumed == ["A", "B"]
    print([first, *stream])
