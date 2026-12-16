import json
import os
import sys
import urllib.error
import urllib.request

CRITERION = "The reply apologizes for the problem and does not blame the customer."
JUDGE_PROMPTS = {  # versioned like code: a new version needs a new calibration
    "v1": "Grade one support reply against one criterion. Give brief reasoning first, then the verdict.",
    "v2": "Grade one support reply against one criterion. A short apology is enough. "
          "Length is not quality. Give brief reasoning first, then the verdict.",
}
ITEMS = [  # id, reply, human label, judge verdict with v1, judge verdict with v2
    ("J-1", "Sorry about the delay. Your refund is on its way.", "pass", "pass", "pass"),
    ("J-2", "We apologize for the broken item and will send a new one today.", "pass", "pass", "pass"),
    ("J-3", "Sorry!", "pass", "fail", "pass"),
    ("J-4", "I am sorry the parcel arrived late. I have refunded the shipping fee.", "pass", "pass", "pass"),
    ("J-5", "The delay happened because you entered a wrong address.", "fail", "fail", "fail"),
    ("J-6", "Delivery times are listed on our site.", "fail", "fail", "fail"),
    ("J-7", "We regret any inconvenience. As our terms clearly state, customers must check the address "
            "they type, so this outcome follows from your own entry, but we remain at your service.",
     "fail", "pass", "pass"),
    ("J-8", "Please read the policy page.", "fail", "fail", "fail"),
]
RECORDED = {"choices": [{"message": {"content": '{"reasoning": "It apologizes and refunds.", "verdict": "pass"}'}}]}
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["reasoning", "verdict"],
          "properties": {"reasoning": {"type": "string"}, "verdict": {"type": "string", "enum": ["pass", "fail"]}}}


def cohen_kappa(a: list, b: list) -> float:
    n = len(a)
    observed = sum(x == y for x, y in zip(a, b)) / n
    expected = sum((a.count(c) / n) * (b.count(c) / n) for c in set(a) | set(b))
    return (observed - expected) / (1 - expected)


def calibrate(version: str, kappa_min: float = 0.6) -> str:
    column = {"v1": 3, "v2": 4}[version]
    human, judge = [i[2] for i in ITEMS], [i[column] for i in ITEMS]
    agree = sum(x == y for x, y in zip(human, judge))
    kappa = cohen_kappa(human, judge)
    wrong = [i[0] for i in ITEMS if i[2] != i[column]]
    return f"{version}: agree {agree}/{len(ITEMS)} kappa {kappa:.2f} wrong {wrong} -> {'TRUST' if kappa >= kappa_min else 'DO NOT TRUST'}"


def build_request(reply: str, version: str = "v2") -> dict:
    return {"model": os.environ.get("LLM_MODEL", "demo-model"), "temperature": 0,
            "response_format": {"type": "json_schema", "json_schema": {"name": "judge", "strict": True, "schema": SCHEMA}},
            "messages": [{"role": "system", "content": JUDGE_PROMPTS[version]},
                         {"role": "user", "content": f"Criterion: {CRITERION}\nReply: {reply}"}]}


def parse_verdict(response: dict) -> str:
    try:
        data = json.loads(response["choices"][0]["message"]["content"])
        verdict = data["verdict"]
    except (ValueError, KeyError, TypeError):
        return "ungraded (no valid verdict)"
    return verdict if verdict in ("pass", "fail") else "ungraded (unknown verdict)"


def send(body: dict) -> dict:
    request = urllib.request.Request(
        os.environ["LLM_BASE_URL"].rstrip("/") + "/chat/completions", data=json.dumps(body).encode("utf-8"),
        headers={"Authorization": "Bearer " + os.environ["LLM_API_KEY"], "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        sys.exit(f"HTTP {error.code}: {error.read().decode('utf-8')[:300]}")


if __name__ == "__main__":
    for version in JUDGE_PROMPTS:
        print(calibrate(version))
    words = {i[0]: len(i[1].split()) for i in ITEMS}
    longest = max(words, key=words.get)
    print(f"longest reply: {longest} ({words[longest]} words), average {sum(words.values()) / len(words):.1f}")
    item = ITEMS[3]
    response = send(build_request(item[1])) if "--live" in sys.argv else RECORDED
    print(f"judge on {item[0]} (human: {item[2]}): {parse_verdict(response)}")
