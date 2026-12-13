from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

@contextmanager
def report_writer(path: Path):
    stream = path.open("w", encoding="utf-8")
    try:
        yield stream
    finally:
        stream.close()

if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        path = Path(directory) / "report.txt"
        with report_writer(path) as output:
            output.write("Report ready\n")
        assert output.closed
        try:
            with report_writer(path) as interrupted:
                raise RuntimeError("Simulated formatting error")
        except RuntimeError:
            assert interrupted.closed
        else:
            raise AssertionError("Unexpected suppression")
    print("closed on success and failure")
