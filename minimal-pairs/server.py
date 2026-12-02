"""Minimal pairs trainer server.  python3 server.py [port] [--lan]

Serves the app and keeps results in stats.json: {contrast_id: "TFTT..."} (T = correct).
Listens on localhost only; --lan listens on all interfaces so a phone on the same
Wi-Fi can open http://<this-machine's-ip>:<port>/.
"""
import json
import os
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

D = os.path.dirname(os.path.abspath(__file__))
STATS = os.path.join(D, "stats.json")
LOCK = threading.Lock()


def load_stats():
    if os.path.exists(STATS):
        with open(STATS, encoding="utf-8") as f:
            return json.load(f)
    return {}


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=D, **kw)

    def send_json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/api/stats":
            with LOCK:
                return self.send_json(load_stats())
        if self.path.split("?")[0].endswith((".py", "stats.json")):
            return self.send_error(404)
        return super().do_GET()

    def do_POST(self):
        if self.path != "/api/result":
            return self.send_error(404)
        try:
            data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            cid, ok = str(data["contrast"]), bool(data["ok"])
        except (ValueError, KeyError):
            return self.send_error(400)
        with LOCK:
            stats = load_stats()
            stats[cid] = stats.get(cid, "") + ("T" if ok else "F")
            tmp = STATS + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(stats, f, ensure_ascii=False, indent=1)
            os.replace(tmp, STATS)
        return self.send_json({"log": stats[cid]})

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--lan"]
    port = int(args[0]) if args else 8770
    host = "0.0.0.0" if "--lan" in sys.argv else "127.0.0.1"
    print(f"Minimal pairs trainer: http://localhost:{port}/" + ("  (also on LAN)" if host == "0.0.0.0" else ""), flush=True)
    ThreadingHTTPServer((host, port), Handler).serve_forever()
