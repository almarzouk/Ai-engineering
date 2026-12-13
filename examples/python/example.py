from argparse import ArgumentParser

def total_cents(amounts: list[int]) -> int:
    return sum(amounts)

if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("amounts", type=int, nargs="+")
    print(total_cents(parser.parse_args().amounts))
