import os
import subprocess
import sys
import tempfile
from pathlib import Path

PYPROJECT = Path(__file__).parent / "pyproject.toml"
REQUIRED_TABLES = {"build-system", "project"}
REQUIRED_KEYS = ("name", "version", "requires-python", "dependencies")


def check_pyproject(text: str) -> list:
    lines = [line.strip() for line in text.splitlines()]
    tables = {line.strip("[]") for line in lines if line.startswith("[")}
    problems = ["missing table [%s]" % name for name in sorted(REQUIRED_TABLES - tables)]
    for key in REQUIRED_KEYS:
        if not any(line.startswith(key + " =") for line in lines):
            problems.append("missing key %s" % key)
    return problems


def build_package(root: Path) -> None:
    package = root / "src" / "invoice_tools"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("def total(cents):\n    return sum(cents)\n")
    (package / "__main__.py").write_text(
        "from invoice_tools import total\nprint('total:', total([1000, 250]))\n"
    )


def run_package(root: Path, src_on_path: bool) -> str:
    env = {key: value for key, value in os.environ.items() if key != "PYTHONPATH"}
    if src_on_path:
        env["PYTHONPATH"] = str(root / "src")
    result = subprocess.run(
        [sys.executable, "-m", "invoice_tools"],
        cwd=root, env=env, capture_output=True, text=True,
    )
    if "No module named" in result.stderr:
        return "exit %d: package not importable" % result.returncode
    return "exit %d: %s" % (result.returncode, result.stdout.strip())


if __name__ == "__main__":
    print("pyproject problems:", check_pyproject(PYPROJECT.read_text(encoding="utf-8")))
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        build_package(root)
        print(run_package(root, src_on_path=False))
        print(run_package(root, src_on_path=True))
