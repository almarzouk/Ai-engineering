import json
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

FLAKY_CALLS = {"count": 0}


class Handler(BaseHTTPRequestHandler):
    def send_json(self, status, body):
        data = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/tickets/1":
            self.send_json(200, {"id": 1, "status": "open"})
        elif self.path == "/flaky":
            FLAKY_CALLS["count"] += 1
            if FLAKY_CALLS["count"] < 3:
                self.send_json(500, {"error": "temporary failure"})
            else:
                self.send_json(200, {"ok": True})
        else:
            self.send_json(404, {"error": "ticket not found"})

    def do_POST(self):
        payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.send_json(201, {"id": 2, "subject": payload["subject"]})

    def log_message(self, *args):
        pass


def call(method, url, payload=None, timeout=5):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = urllib.request.Request(url, data=data, method=method)
    request.add_header("Accept", "application/json")
    if data is not None:
        request.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read())


def get_with_retry(url, attempts=3, sleep=None):
    for attempt in range(1, attempts + 1):
        status, body = call("GET", url)
        if status < 500 or attempt == attempts:
            return status, body
        sleep(0.5 * 2 ** (attempt - 1))


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d" % server.server_port
    print(call("GET", base + "/tickets/1"))
    print(call("POST", base + "/tickets", {"subject": "Refund"}))
    print(call("GET", base + "/tickets/99"))
    delays = []
    print(get_with_retry(base + "/flaky", sleep=delays.append), delays)
    server.shutdown()
