from collections import defaultdict

def summarize(samples) -> dict:
    metrics = defaultdict(lambda: [0, 0.0])
    for route, status, seconds in samples:
        key = (route, f"{status // 100}xx")
        metrics[key][0] += 1
        metrics[key][1] += seconds
    return dict(metrics)

if __name__ == "__main__":
    report = summarize([
        ("read_document", 200, 0.1), ("read_document", 200, 0.2),
        ("read_document", 404, 0.03),
    ])
    hits, seconds = report["read_document", "2xx"]
    assert report["read_document", "4xx"][0] == 1
    print(f"{hits} {seconds:.2f}")
