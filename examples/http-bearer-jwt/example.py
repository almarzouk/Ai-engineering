import base64
import hashlib
import hmac
import json

SECRET = b"demo-secret-change-me"
AUDIENCE = "support-api"


def b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def sign(header: dict, claims: dict) -> str:
    head = b64(json.dumps(header, separators=(",", ":")).encode())
    body = b64(json.dumps(claims, separators=(",", ":")).encode())
    mac = hmac.new(SECRET, f"{head}.{body}".encode(), hashlib.sha256).digest()
    return f"{head}.{body}.{b64(mac)}"


def verify(token: str, now: int) -> dict:
    try:
        head, body, signature = token.split(".")
        header, claims = json.loads(unb64(head)), json.loads(unb64(body))
        given = unb64(signature)
    except ValueError:
        raise ValueError("malformed token") from None
    if not isinstance(header, dict) or header.get("alg") != "HS256":
        raise ValueError("unsupported algorithm")
    expected = hmac.new(SECRET, f"{head}.{body}".encode(), hashlib.sha256).digest()
    if not hmac.compare_digest(expected, given):
        raise ValueError("bad signature")
    if claims.get("aud") != AUDIENCE:
        raise ValueError("wrong audience")
    if claims.get("exp", 0) <= now:
        raise ValueError("token expired")
    return claims


def bearer(authorization: str) -> str:
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise ValueError("expected Authorization: Bearer <token>")
    return token


def attempt(label: str, token: str, now: int) -> None:
    try:
        print(label, "->", verify(token, now)["sub"])
    except ValueError as error:
        print(label, "-> rejected:", error)


if __name__ == "__main__":
    header, claims = {"alg": "HS256", "typ": "JWT"}, {"sub": "agent-7", "aud": AUDIENCE, "exp": 1000}
    token = sign(header, claims)
    attempt("valid", bearer("Bearer " + token), now=900)
    attempt("expired", token, now=1000)
    head, body, signature = token.split(".")
    forged = b64(json.dumps({**claims, "sub": "admin", "exp": 9999}).encode())
    attempt("tampered", f"{head}.{forged}.{signature}", now=900)
    unsigned = b64(json.dumps({"alg": "none"}).encode()) + "." + body + "."
    attempt("alg none", unsigned, now=900)
    attempt("wrong aud", sign(header, {**claims, "aud": "other-api"}), now=900)
