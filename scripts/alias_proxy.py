#!/usr/bin/env python3
"""Model-name alias proxy for free dev runs (standard library only).

Graders of the `rubric` and `checks-judge` dev tasks ask their judge endpoint for a
fixed model name (the leaderboard judge). On a dev box without that model, this proxy
stands where `kit/model_proxy` would: it accepts OpenAI Chat Completions requests,
replaces the requested model name by the one configured here, forwards the request to
an OpenAI-compatible upstream with the upstream key, and returns the reply unchanged.

Scores judged this way are for internal comparison only; they are not leaderboard scores.

Environment:
  UPSTREAM_BASE_URL   e.g. https://integrate.api.nvidia.com/v1
  UPSTREAM_API_KEY    key for the upstream (never logged)
  PROXY_KEY           key clients must present as a Bearer token
  ALIAS_MODEL         upstream model every request is sent to
  PROXY_HOST/PORT     default 0.0.0.0:4000 (verifier containers come in over Docker's bridge)
  PROXY_LOG           optional path; one line per call (asked model, status, seconds, tokens), no bodies
  PROXY_DROP          comma-separated request fields to drop (default: reasoning_effort,thinking)
  PROXY_RETRIES       retries on 429/5xx/network errors (default 6)
"""
import http.server
import json
import os
import socketserver
import sys
import time
import urllib.error
import urllib.request

UP = os.environ["UPSTREAM_BASE_URL"].rstrip("/")
UP_KEY = os.environ["UPSTREAM_API_KEY"]
KEY = os.environ["PROXY_KEY"]
ALIAS = os.environ["ALIAS_MODEL"]
LOG = os.environ.get("PROXY_LOG", "")
DROP = [k for k in os.environ.get("PROXY_DROP", "reasoning_effort,thinking").split(",") if k]
RETRIES = int(os.environ.get("PROXY_RETRIES", "6"))


def log(line: str) -> None:
    line = time.strftime("%H:%M:%S ") + line
    if LOG:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    else:
        print(line, file=sys.stderr, flush=True)


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args) -> None:  # silence the default access log
        return

    def _send(self, status: int, body: bytes, ctype: str = "application/json") -> None:
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _authorised(self) -> bool:
        return self.headers.get("Authorization", "") == f"Bearer {KEY}"

    def do_GET(self) -> None:
        if self.path.rstrip("/").endswith("/models"):
            if not self._authorised():
                return self._send(401, b'{"error": "bad key"}')
            return self._send(200, json.dumps({"object": "list", "data": [{"id": ALIAS, "object": "model"}]}).encode())
        self._send(200, b'{"status": "ok"}')

    def do_POST(self) -> None:
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if not self._authorised():
            return self._send(401, b'{"error": "bad key"}')
        if not self.path.split("?")[0].rstrip("/").endswith("/chat/completions"):
            return self._send(404, b'{"error": "only chat/completions is served"}')
        try:
            data = json.loads(raw)
        except ValueError:
            return self._send(400, b'{"error": "body is not JSON"}')
        asked = str(data.get("model", ""))
        data["model"] = ALIAS
        for k in DROP:
            data.pop(k, None)
        stream = bool(data.get("stream"))
        body = json.dumps(data).encode()
        t0 = time.time()
        status, out, ctype = 502, b'{"error": "upstream unreachable"}', "application/json"
        for attempt in range(RETRIES + 1):
            req = urllib.request.Request(
                UP + "/chat/completions", data=body, method="POST",
                headers={"Authorization": f"Bearer {UP_KEY}", "Content-Type": "application/json",
                         "Accept": "text/event-stream" if stream else "application/json"})
            wait = min(60.0, 5.0 * 2 ** attempt)
            try:
                with urllib.request.urlopen(req, timeout=1800) as r:
                    ctype = r.headers.get("Content-Type", "application/json")
                    if stream:
                        self.send_response(r.status)
                        self.send_header("Content-Type", ctype)
                        self.send_header("Transfer-Encoding", "chunked")
                        self.end_headers()
                        n = 0
                        while True:
                            chunk = r.read1(65536)
                            if not chunk:
                                break
                            n += len(chunk)
                            self.wfile.write(f"{len(chunk):x}\r\n".encode() + chunk + b"\r\n")
                            self.wfile.flush()
                        self.wfile.write(b"0\r\n\r\n")
                        log(f"asked={asked} -> {ALIAS} stream status={r.status} {time.time() - t0:.1f}s bytes={n}")
                        return
                    status, out = r.status, r.read()
                    break
            except urllib.error.HTTPError as e:
                status, out = e.code, e.read()
                ctype = e.headers.get("Content-Type", "application/json")
                if e.code not in (408, 429, 500, 502, 503, 504) or attempt == RETRIES:
                    break
                try:
                    wait = max(wait, float(e.headers.get("Retry-After") or 0))
                except ValueError:
                    pass
            except OSError as e:  # timeouts, resets, DNS
                status, out = 502, json.dumps({"error": f"upstream: {type(e).__name__}"}).encode()
                if attempt == RETRIES:
                    break
            time.sleep(wait)
        usage = ""
        try:
            u = json.loads(out).get("usage") or {}
            usage = f" in={u.get('prompt_tokens')} out={u.get('completion_tokens')}"
        except (ValueError, AttributeError):
            pass
        log(f"asked={asked} -> {ALIAS} status={status} {time.time() - t0:.1f}s tries={attempt + 1}{usage}")
        self._send(status, out, ctype)


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


if __name__ == "__main__":
    host, port = os.environ.get("PROXY_HOST", "0.0.0.0"), int(os.environ.get("PROXY_PORT", "4000"))
    log(f"alias proxy on {host}:{port} -> {UP} model {ALIAS}")
    Server((host, port), Handler).serve_forever()
