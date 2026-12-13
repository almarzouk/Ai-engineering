if __name__ == "__main__":
    invoices = ["A-1", "A-2", "A-3"]
    iterator = iter(invoices)
    first = next(iterator)
    remaining = list(iterator)
    marker = next(iterator, "exhausted")
    assert iter(iterator) is iterator
    assert list(iter(invoices)) == invoices
    print(first, remaining, marker)
