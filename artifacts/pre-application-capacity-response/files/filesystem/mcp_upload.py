#!/usr/bin/env python3
"""Upload the response docx to the Nextcloud document store via direct MCP HTTP call.
Python reads the file and base64-encodes it, so the bytes are exact (no model reproduction)."""
import json, urllib.request, urllib.error, base64, hashlib, sys

URL = "http://localhost:8107/mcp"
LOCAL = "/filesystem/ALN-108_PreApplication_Response.docx"
DEST = "/DER_Program/Correspondence/2025-07-14_ALN-108_PreApplication_Response.docx"

class Mcp:
    def __init__(self):
        self.sess = None
        self.id = 0
    def _next(self): self.id += 1; return self.id
    def call(self, method, params=None):
        body = json.dumps({"jsonrpc":"2.0","id":self._next(),"method":method,"params":params or {}}).encode()
        h = {"Content-Type":"application/json","Accept":"application/json, text/event-stream"}
        if self.sess: h["Mcp-Session-Id"] = self.sess
        req = urllib.request.Request(URL, data=body, headers=h, method="POST")
        r = urllib.request.urlopen(req, timeout=120)
        if not self.sess:
            self.sess = r.headers.get("Mcp-Session-Id")
        txt = r.read().decode()
        return self._parse(txt)
    def notify(self, method, params=None):
        body = json.dumps({"jsonrpc":"2.0","method":method,"params":params or {}}).encode()
        h = {"Content-Type":"application/json","Accept":"application/json, text/event-stream"}
        if self.sess: h["Mcp-Session-Id"] = self.sess
        req = urllib.request.Request(URL, data=body, headers=h, method="POST")
        r = urllib.request.urlopen(req, timeout=120)
        return r.status
    def _parse(self, txt):
        # SSE: lines "data: {...}"
        for line in txt.splitlines():
            if line.startswith("data:"):
                payload = line[5:].strip()
                if payload:
                    return json.loads(payload)
        return json.loads(txt)

m = Mcp()
# 1. initialize
res = m.call("initialize", {"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"py","version":"1"}})
print("init ok, session:", m.sess)

# 2. initialized notification
st = m.notify("notifications/initialized")
print("initialized sent:", st)

# 3. read file, base64 (exact bytes)
data = open(LOCAL, "rb").read()
print("local md5:", hashlib.md5(data).hexdigest(), "size:", len(data))
b64 = base64.b64encode(data).decode()
print("b64 len:", len(b64), "div4:", len(b64)%4==0)

# 4. call upload_file
res = m.call("tools/call", {"name":"upload_file","arguments":{"request":{"path":DEST,"content_base64":b64}}})
print("upload result:", json.dumps(res)[:500])
err = None
if "result" in res and "isError" in res["result"]:
    err = res["result"].get("isError")
elif "error" in res:
    err = res["error"]
print("isError/err:", err)
