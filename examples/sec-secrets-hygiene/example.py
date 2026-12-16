import math
import re
from collections import Counter

# Example prefix rules. Check each provider's documentation for its current key formats.
PREFIXES = {"sk-": "llm_api_key", "AKIA": "aws_access_key_id", "ghp_": "github_classic_token"}
TOKEN = re.compile(r"[A-Za-z0-9_\-+/]{20,}")
ENTROPY_THRESHOLD = 4.0  # example value: bits per character

BLOBS = {
    "app/config.py": 'MODEL = "support-assistant-default"\nLLM_API_KEY = "sk-FAKE-q8Zr2LmXv7KpW4tNcY9bHs3J"',
    "docs/setup.md": "Set aws_access_key_id = AKIAIOSFODNN7EXAMPLE in your shell.",
    "prompts/system.txt": "You are the shop assistant.\nInternal token: 9fQx2LmZ7vKp4WtN8cRy3HbJ6sDe1UaG",
    ".env.example": "LLM_API_KEY=replace-with-your-own-key\nORDER_PREFIX=INV-2026-000123",
}


def entropy(text: str) -> float:
    counts = Counter(text)
    return -sum(n / len(text) * math.log2(n / len(text)) for n in counts.values())


def classify(token: str):
    for prefix, kind in PREFIXES.items():
        if token.startswith(prefix):
            return kind
    if entropy(token) >= ENTROPY_THRESHOLD:
        return "high_entropy"
    return None


def scan(blobs: dict) -> list:
    """Report where a secret-like token sits. Never print the full value."""
    findings = []
    for path, text in blobs.items():
        for number, line in enumerate(text.splitlines(), 1):
            for token in TOKEN.findall(line):
                kind = classify(token)
                if kind:
                    findings.append((path, number, kind, token[:6] + "...", round(entropy(token), 2)))
    return findings


if __name__ == "__main__":
    findings = scan(BLOBS)
    for path, line, kind, preview, bits in findings:
        print(f"{path}:{line} {kind} {preview} entropy={bits}")
    print(f"{len(findings)} findings, commit {'blocked' if findings else 'allowed'}")
