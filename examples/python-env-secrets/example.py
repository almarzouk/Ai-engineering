import tempfile
from pathlib import Path

REQUIRED = ("SUPPORT_API_KEY", "SUPPORT_BASE_URL")
OPTIONAL = {"SUPPORT_TIMEOUT": "10"}


def parse_env(text: str) -> dict:
    values = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[key.strip()] = value
    return values


def load_settings(environ: dict) -> dict:
    missing = [name for name in REQUIRED if not environ.get(name)]
    if missing:
        raise RuntimeError("Missing environment variables: " + ", ".join(missing))
    settings = {name: environ[name] for name in REQUIRED}
    for name, default in OPTIONAL.items():
        settings[name] = environ.get(name, default)
    return settings


def mask(secret: str) -> str:
    if len(secret) <= 8:
        return "****"
    return secret[:3] + "****" + secret[-2:]


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        env_file = Path(folder) / ".env"
        env_file.write_text(
            "# support service\n"
            'SUPPORT_API_KEY="sk-demo-12345678"\n'
            "SUPPORT_BASE_URL=https://support.example.test\n"
            "SUPPORT_TIMEOUT = 30\n",
            encoding="utf-8",
        )
        file_values = parse_env(env_file.read_text(encoding="utf-8"))
    settings = load_settings({**file_values, "SUPPORT_TIMEOUT": "5"})
    print("timeout:", settings["SUPPORT_TIMEOUT"])
    print("key:", mask(settings["SUPPORT_API_KEY"]))
    try:
        load_settings({"SUPPORT_TIMEOUT": "5"})
    except RuntimeError as error:
        print(error)
