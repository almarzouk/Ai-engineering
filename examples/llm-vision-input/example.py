import base64
import json
import os
import re
import struct
import sys
import urllib.error
import urllib.request
import zlib

MAX_IMAGE_BYTES = 200_000  # example limit; resize before sending anything larger
RECORDED = {"choices": [{"message": {"role": "assistant", "content": '{"invoice_id": "INV-2041", "total": "1150.00"}'}, "finish_reason": "stop"}]}


def png_bytes(width: int, height: int) -> bytes:
    """A valid grayscale PNG: white page with a dark band, built without image libraries."""
    rows = b"".join(b"\x00" + bytes(40 if 10 <= y < 14 else 255 for _ in range(width)) for y in range(height))

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    header = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")


def build_request(image: bytes, model: str = "demo-model") -> dict:
    if len(image) > MAX_IMAGE_BYTES:
        raise ValueError(f"image is {len(image)} bytes, resize it below {MAX_IMAGE_BYTES}")
    data_url = "data:image/png;base64," + base64.b64encode(image).decode("ascii")
    content = [
        {"type": "text", "text": 'Read the invoice. Reply with JSON: {"invoice_id": "...", "total": "..."}.'},
        {"type": "image_url", "image_url": {"url": data_url}},
    ]
    return {"model": model, "messages": [{"role": "user", "content": content}]}


def parse_fields(response: dict) -> dict:
    fields = json.loads(response["choices"][0]["message"]["content"])
    if not re.fullmatch(r"INV-\d+", str(fields.get("invoice_id"))):
        raise ValueError(f"bad invoice_id: {fields.get('invoice_id')!r}")
    if not re.fullmatch(r"\d+\.\d{2}", str(fields.get("total"))):
        raise ValueError(f"bad total: {fields.get('total')!r}")
    return fields


def send(body: dict) -> dict:
    url = os.environ["LLM_BASE_URL"].rstrip("/") + "/chat/completions"
    headers = {"Authorization": "Bearer " + os.environ["LLM_API_KEY"], "Content-Type": "application/json"}
    try:
        with urllib.request.urlopen(urllib.request.Request(url, json.dumps(body).encode(), headers), timeout=60) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        sys.exit(f"HTTP {error.code}: {error.read().decode('utf-8')[:200].strip()}")
    except (urllib.error.URLError, TimeoutError) as error:
        sys.exit(f"request failed: {error}")


if __name__ == "__main__":
    image = png_bytes(120, 40)
    live = "--live" in sys.argv
    body = build_request(image, os.environ.get("LLM_MODEL", "demo-model")) if live else build_request(image)
    payload = json.dumps(body).encode("utf-8")
    url = body["messages"][0]["content"][1]["image_url"]["url"]
    print("png bytes:", len(image))
    print("base64 chars:", len(url.split(",", 1)[1]), f"(x{len(url.split(',', 1)[1]) / len(image):.2f})")
    print("parts:", [part["type"] for part in body["messages"][0]["content"]])
    print("payload bytes:", len(payload))
    response = send(body) if live else RECORDED
    try:
        print("fields:", parse_fields(response))
    except ValueError as error:  # json.JSONDecodeError is a ValueError too
        sys.exit(f"rejected: {error}")
