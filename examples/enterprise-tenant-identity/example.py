def authorize(token: str, requested: str, sessions: dict, memberships: dict) -> int:
    user = sessions.get(token)
    if user is None:
        return 401
    if requested not in memberships.get(user, set()):
        return 403
    return 200

if __name__ == "__main__":
    sessions = {"classroom-session": "reviewer"}
    memberships = {"reviewer": {"office"}}
    results = [authorize(token, tenant, sessions, memberships) for token, tenant in [
        ("classroom-session", "office"), ("classroom-session", "warehouse"), ("expired", "office"),
    ]]
    assert results == [200, 403, 401]
    print(*results)
