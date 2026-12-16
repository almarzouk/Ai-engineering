PERMISSIONS = {"reader": {"read"}, "editor": {"read", "write"}}

def can_act(memberships: dict, tenant: str, action: str) -> bool:
    role = memberships.get(tenant)
    return action in PERMISSIONS.get(role, set())

if __name__ == "__main__":
    memberships = {"office": "editor", "warehouse": "reader"}
    assert not can_act(memberships, "unknown", "read")
    print(
        can_act(memberships, "office", "write"),
        can_act(memberships, "warehouse", "write"),
        can_act(memberships, "warehouse", "read"),
    )
