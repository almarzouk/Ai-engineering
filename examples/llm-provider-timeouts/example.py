import httpx

def classify(client: httpx.Client, text: str) -> str:
    for attempt in range(2):
        try:
            response = client.post("/classify", json={"text": text})
            response.raise_for_status()
            return response.json()["label"]
        except httpx.ReadTimeout:
            if attempt == 1:
                raise
    raise AssertionError("Retry loop did not finish")

if __name__ == "__main__":
    calls = []

    def provider(request):
        calls.append(request)
        if len(calls) == 1:
            raise httpx.ReadTimeout("Mock delayed response", request=request)
        return httpx.Response(200, json={"label": "accepted"})

    with httpx.Client(
        base_url="https://provider.test", transport=httpx.MockTransport(provider),
        timeout=httpx.Timeout(2.0, connect=0.5),
    ) as client:
        label = classify(client, "Return request")
    assert len(calls) == 2
    print(label, len(calls))
