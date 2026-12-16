import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import get_ident

def load_report(path: Path):
    return path.read_text(encoding="utf-8"), get_ident()

async def main():
    with TemporaryDirectory() as directory:
        path = Path(directory) / "report.txt"
        path.write_text("report", encoding="utf-8")
        text, worker = await asyncio.to_thread(load_report, path)
        assert worker != get_ident()
        print(text, "read in worker")

if __name__ == "__main__":
    asyncio.run(main())
