import json
import re
import sys
import tempfile
from pathlib import Path

MINIMUMS = {"grounded": 0.90, "abstention": 0.75}  # example thresholds
MAX_DROP = 0.03  # allowed fall against the baseline
MAX_COST = 2.00  # USD per evaluation run, example


def gate(results: dict, baseline: dict) -> list:
    problems = []
    for name, minimum in MINIMUMS.items():
        score = results.get(name)
        if score is None:
            problems.append(f"{name}: missing from results")
            continue
        if score < minimum:
            problems.append(f"{name}: {score:.2f} is below the minimum {minimum:.2f}")
        if name in baseline and round(baseline[name] - score, 4) > MAX_DROP:
            problems.append(f"{name}: fell {baseline[name] - score:.2f} from the baseline {baseline[name]:.2f}")
    if results.get("cost_usd", 0) > MAX_COST:
        problems.append(f"cost_usd: {results['cost_usd']:.2f} is above {MAX_COST:.2f}")
    return problems


def main(argv: list) -> int:
    results, baseline = (json.loads(Path(p).read_text()) for p in argv)
    problems = gate(results, baseline)
    print("\n".join(f"  FAIL {p}" for p in problems) or "  PASS all gates")
    return 1 if problems else 0  # a non-zero exit code fails the CI job


def check_workflow(text: str) -> list:
    problems = []
    for line in text.splitlines():
        stripped = line.strip().lstrip("- ")
        if stripped.startswith("uses:") and not re.search(r"@(v\d+|[0-9a-f]{40})$", stripped):
            problems.append(f"action is not pinned: {stripped}")
        if "secrets." in line and not re.fullmatch(r"[A-Z_]+: \$\{\{ secrets\.\w+ \}\}", stripped):
            problems.append(f"secret used outside an env entry: {stripped}")
    if "if: always()" not in text:
        problems.append("results are not uploaded when the gate fails")
    return problems


if __name__ == "__main__":
    if len(sys.argv) > 1:  # in CI: python gate.py results.json baseline.json
        sys.exit(main(sys.argv[1:]))
    baseline = {"grounded": 0.94, "abstention": 0.80}
    runs = {"good": {"grounded": 0.95, "abstention": 0.82, "cost_usd": 1.2},
            "regressed": {"grounded": 0.90, "abstention": 0.70, "cost_usd": 2.6}}
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "baseline.json").write_text(json.dumps(baseline))
        for name, results in runs.items():
            (Path(tmp) / "results.json").write_text(json.dumps(results))
            print(name)
            print("  exit code", main([str(Path(tmp) / "results.json"), str(Path(tmp) / "baseline.json")]))
    print("ci.yml problems:", check_workflow((Path(__file__).parent / "ci.yml").read_text()))
