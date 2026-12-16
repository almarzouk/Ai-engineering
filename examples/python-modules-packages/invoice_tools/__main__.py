from argparse import ArgumentParser

from .totals import total_cents


def main():
    parser = ArgumentParser()
    parser.add_argument("amounts", nargs="+", type=int)
    args = parser.parse_args()
    print(total_cents(args.amounts))


if __name__ == "__main__":
    main()
