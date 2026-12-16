import json
import re
from pathlib import Path

SECRET_NAME = re.compile(r"KEY|TOKEN|SECRET|PASSWORD", re.I)
BAD_SAMPLE = """FROM python:latest
COPY . .
RUN pip install -r requirements.txt
ENV OPENAI_API_KEY=changeme
CMD uvicorn main:app
"""


def parse(text: str) -> list:
    """Return (INSTRUCTION, arguments) pairs, joining lines that end with a backslash."""
    out = []
    for line in re.sub(r"\\\n", " ", text).splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            name, _, args = line.partition(" ")
            out.append((name.upper(), args.strip()))
    return out


def first(items, name, containing=""):
    return next((i for i, (n, a) in enumerate(items) if n == name and containing in a), None)


def declared_names(items) -> list:
    names = []
    for name, args in items:
        if name in ("ENV", "ARG"):
            names += re.findall(r"(\w+)=", args) or args.split()[:1]
    return names


def is_exec_form(text: str) -> bool:
    try:
        return isinstance(json.loads(text), list)
    except ValueError:
        return False


def check(text: str, ignore_lines: list) -> dict:
    items = parse(text)
    names = [n for n, _ in items]
    image = items[0][1].split()[0] if items and items[0][0] == "FROM" else ""
    users = [a for n, a in items if n == "USER"]
    req, pip = first(items, "COPY", "requirements"), first(items, "RUN", "pip install")
    other = next((i for i, (n, a) in enumerate(items) if n == "COPY" and "requirements" not in a), None)
    cmd = [a for n, a in items if n == "CMD"]
    return {
        "pinned_tag": "@sha256:" in image or (":" in image.split("/")[-1] and not image.endswith(":latest")),
        "non_root_user": bool(users) and users[-1] not in ("root", "0"),
        "deps_before_source": None not in (req, pip, other) and req < pip < other,
        "no_secret_env": not any(SECRET_NAME.search(k) for k in declared_names(items)),
        "exec_form_cmd": bool(cmd) and is_exec_form(cmd[-1]),
        "has_healthcheck": "HEALTHCHECK" in names,
        "dockerignore_secrets": {".env", ".git"} <= set(ignore_lines),
    }


def report(title: str, results: dict) -> None:
    print(title)
    for rule, ok in results.items():
        print(f"  {'PASS' if ok else 'FAIL'} {rule}")


if __name__ == "__main__":
    here = Path(__file__).parent
    ignore = [l.strip() for l in (here / ".dockerignore").read_text().splitlines() if l.strip() and l[0] != "#"]
    report("Dockerfile", check((here / "Dockerfile").read_text(), ignore))
    report("bad sample", check(BAD_SAMPLE, []))
