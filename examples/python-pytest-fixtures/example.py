from pathlib import Path
import subprocess
import sys

import pytest

@pytest.fixture
def report(tmp_path: Path) -> Path:
    path = tmp_path / "report.txt"
    path.write_text("fresh", encoding="utf-8")
    return path

def test_mutation(report):
    report.write_text("changed", encoding="utf-8")
    assert report.read_text(encoding="utf-8") == "changed"

def test_fresh_resource(report):
    assert report.read_text(encoding="utf-8") == "fresh"

if __name__ == "__main__":
    subprocess.run([sys.executable, "-m", "pytest", "-q", __file__], check=True, capture_output=True)
    print("fixture tests passed")
