RESOURCES = {
    ("office", "invoice://events/E-1"): "pending_review",
    ("warehouse", "invoice://events/E-1"): "approved",
}

def read_resource(tenant: str, uri: str) -> str:
    return RESOURCES.get((tenant, uri), "unavailable")

if __name__ == "__main__":
    target = "invoice://events/E-1"
    assert read_resource("warehouse", target) == "approved"
    assert read_resource("office", "file:///etc/hosts") == "unavailable"
    print(read_resource("office", target), read_resource("unknown", target))
