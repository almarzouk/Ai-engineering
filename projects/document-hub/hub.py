"""Local document hub milestone: inventory and inspect synthetic text files."""
from argparse import ArgumentParser
import hashlib
import json
from pathlib import Path


def inventory(directory: Path) -> list:
    if not directory.is_dir():
        raise ValueError("Expected a document directory")
    records = []
    for path in sorted(directory.glob("*.txt")):
        if path.is_symlink() or not path.is_file():
            continue
        with path.open("rb") as source:
            content = source.read(1_000_001)
        if len(content) > 1_000_000:
            raise ValueError(f"{path.name}: document exceeds one megabyte")
        records.append({
            "name": path.name,
            "characters": len(content.decode("utf-8")),
            "sha256": hashlib.sha256(content).hexdigest(),
        })
    return records


def main():
    parser = ArgumentParser()
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    try:
        records = inventory(args.directory)
    except (ValueError, OSError) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(records, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
