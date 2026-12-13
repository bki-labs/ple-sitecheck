#!/usr/bin/env python3
"""Opus 5.5 stand-in for free dev runs (standard library only).

Serves the Anthropic Messages API (`POST .../messages`, streaming and not) so that
LiteLLM, configured exactly as the kit's model proxy but with
`model: anthropic/claude-opus-5-5, api_base: http://127.0.0.1:4100`, talks to it as it
would to Claude Opus 5.5. Every request is checked against the request rules Opus 5.5
enforces (a violation is answered with the HTTP 400 the real API gives); the content of
each reply is produced by an OpenAI-compatible upstream (e.g. GLM on NVIDIA's free API).

Emulated Opus 5.5 rules (documented behaviour, December 2026):
  * temperature / top_p / top_k                       -> 400 (sampling removed)
  * thinking {type: disabled} or {type: enabled, budget_tokens}  -> 400 (adaptive only)
  * thinking.block_binding without the controls beta header      -> 400
  * output_config.effort outside low/medium/high/xhigh/max       -> 400
  * unknown top-level fields                          -> 400 (Extra inputs are not permitted)
  * max_tokens missing or > 128000                    -> 400
  * tool_choice {type: any|tool}                      -> 400 (forced tool use removed)
  * last message from the assistant (prefill)         -> 400
  * more than 4 cache_control breakpoints             -> 400
  * empty text blocks; tool_use without a tool_result in the next user turn, or a
    tool_result whose id is not in the previous assistant turn  -> 400
  * tool names outside [a-zA-Z0-9_-]{1,128}; input_schema not an object -> 400
  * preserved thinking: each thinking block's signature binds the system prompt, the
    tool set (name-sorted) and every earlier message (thinking blocks and cache_control
    excluded). A replayed block whose prefix changed -> 400 (ENFORCE=1, an account
    created after 2026-08-31) or is dropped (prefix_mismatch_behavior=drop_block), and
    is always counted in the log.

Environment:
  UPSTREAM_BASE_URL, UPSTREAM_API_KEY, UPSTREAM_MODEL   the model that writes the content
  MOCK_PORT (4100), MOCK_LOG (path, one JSON line per request: verdict, no bodies)
  ENFORCE (1)        reject invalidated thinking blocks with 400 (0 = only log them)
  DUMP_DIR           optional: save each request body (for prefix diffs)
"""
import base64
import hashlib
import hmac
import http.server
import json
import os
import re
import socketserver
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid

UP = os.environ["UPSTREAM_BASE_URL"].rstrip("/")
UP_KEY = os.environ["UPSTREAM_API_KEY"]
UP_MODEL = os.environ["UPSTREAM_MODEL"]
LOG = os.environ.get("MOCK_LOG", "")
ENFORCE = os.environ.get("ENFORCE", "1") == "1"
DUMP = os.environ.get("DUMP_DIR", "")
SECRET = os.urandom(32)
TOP_KEYS = {
    "model", "messages", "system", "max_tokens", "metadata", "stop_sequences", "stream",
    "tools", "tool_choice", "thinking", "output_config", "context_management", "service_tier",
    "container", "mcp_servers", "inference_geo", "speed", "fallbacks", "anthropic_version",
    "cache_control",
}
EFFORTS = {"low", "medium", "high", "xhigh", "max"}
TOOL_NAME = re.compile(r"^[a-zA-Z0-9_-]{1,128}$")
_lock = threading.Lock()
_n = [0]


def log(rec: dict) -> None:
    rec["t"] = time.strftime("%H:%M:%S")
    line = json.dumps(rec, ensure_ascii=False)
    with _lock:
        if LOG:
            with open(LOG, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        else:
            print(line, file=sys.stderr, flush=True)


class Bad(Exception):
    pass


def blocks(content):
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return list(content or [])


def scrub(x):
    """Drops cache_control everywhere (moving markers is not an edit)."""
    if isinstance(x, dict):
        return {k: scrub(v) for k, v in x.items() if k != "cache_control"}
    if isinstance(x, list):
        return [scrub(v) for v in x]
    return x


def norm_block(b):
    # a string and a one-text-block list are the same content (marking a string for the
    # cache turns it into a block, and moving cache markers is not an edit)
    b = scrub(b)
    if b.get("type") == "tool_result" and isinstance(b.get("content"), str):
        b = {**b, "content": [{"type": "text", "text": b["content"]}]}
    return b


def norm_msg(m):
    return {"role": m["role"], "content": [norm_block(b) for b in blocks(m.get("content"))
                                           if b.get("type") not in ("thinking", "redacted_thinking")]}


def prefix_hash(body, upto: int) -> str:
    system = body.get("system")
    tools = sorted((scrub(t) for t in body.get("tools") or []), key=lambda t: t.get("name", ""))
    pre = {"system": scrub(blocks(system)) if system else [], "tools": tools,
           "messages": [norm_msg(m) for m in body["messages"][:upto]]}
    return hashlib.sha256(json.dumps(pre, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def sign(h: str) -> str:
    raw = json.dumps({"h": h, "n": uuid.uuid4().hex}).encode()
    mac = hmac.new(SECRET, raw, hashlib.sha256).hexdigest()[:32]
    return base64.b64encode(raw).decode() + "." + mac


def unsign(sig: str):
    try:
        raw_b64, mac = sig.rsplit(".", 1)
        raw = base64.b64decode(raw_b64)
        if not hmac.compare_digest(mac, hmac.new(SECRET, raw, hashlib.sha256).hexdigest()[:32]):
            return None
        return json.loads(raw)["h"]
    except Exception:
        return None


def check(body: dict, headers) -> tuple[list, list]:
    """Raises Bad for a 400; returns (dropped thinking paths, notes)."""
    notes = []
    extra = set(body) - TOP_KEYS
    if extra:
        raise Bad(f"{sorted(extra)[0]}: Extra inputs are not permitted")
    for k in ("temperature", "top_p", "top_k"):
        if k in body:
            raise Bad(f"`{k}` is deprecated for this model.")
    mt = body.get("max_tokens")
    if not isinstance(mt, int) or mt < 1 or mt > 128000:
        raise Bad(f"max_tokens: {mt} > 128000, which is the maximum allowed number of output tokens for claude-opus-5-5")
    th = body.get("thinking")
    binding = None
    if th is not None:
        t = th.get("type")
        if t == "disabled":
            raise Bad("thinking.type: 'disabled' is not supported for this model. Use output_config.effort to control thinking.")
        if t == "enabled" or "budget_tokens" in th:
            raise Bad("thinking.type.enabled is not supported for this model. Use thinking.type.adaptive and output_config.effort to control thinking behavior.")
        if t != "adaptive":
            raise Bad(f"thinking.type: unknown value {t!r}")
        if "block_binding" in th:
            if "thinking-binding-controls-2026-08-01" not in (headers.get("anthropic-beta") or ""):
                raise Bad("thinking.block_binding: Extra inputs are not permitted")
            binding = th["block_binding"].get("prefix_mismatch_behavior")
    oc = body.get("output_config") or {}
    if "effort" in oc and oc["effort"] not in EFFORTS:
        raise Bad(f"output_config.effort: Input should be 'low', 'medium', 'high', 'xhigh' or 'max'")
    notes.append(f"effort={oc.get('effort', 'default-medium')}")
    tc = body.get("tool_choice")
    if tc and tc.get("type") in ("any", "tool"):
        raise Bad('tool_choice: type "tool" and "any" are not supported for this model.')
    for t in body.get("tools") or []:
        if t.get("type") not in (None, "custom"):
            raise Bad(f"tools: server tool {t.get('type')} not allowed by the proxy")
        if not TOOL_NAME.match(t.get("name", "")):
            raise Bad(f"tools.name: String should match pattern '^[a-zA-Z0-9_-]{{1,128}}$' ({t.get('name')!r})")
        if (t.get("input_schema") or {}).get("type") != "object":
            raise Bad(f"tools.{t.get('name')}.input_schema.type: Input should be 'object'")
    msgs = body.get("messages") or []
    if not msgs:
        raise Bad("messages: at least one message is required")
    if msgs[-1]["role"] == "assistant":
        raise Bad("This model does not support assistant message prefill. The conversation must end with a user message.")
    n_cache = len(re.findall(r'"cache_control"', json.dumps(body)))
    if n_cache > 4:
        raise Bad(f"A maximum of 4 blocks with cache_control may be provided. Found {n_cache}.")
    for i, m in enumerate(msgs):
        if m["role"] not in ("user", "assistant"):
            raise Bad(f"messages.{i}.role: Input should be 'user' or 'assistant'")
        for j, b in enumerate(blocks(m.get("content"))):
            if b.get("type") == "text" and not b.get("text"):
                raise Bad(f"messages.{i}.content.{j}.text: text content blocks must be non-empty")
        if m["role"] == "assistant":
            ids = [b["id"] for b in blocks(m.get("content")) if b.get("type") == "tool_use"]
            if ids:
                nxt = msgs[i + 1] if i + 1 < len(msgs) else None
                got = {b.get("tool_use_id") for b in blocks((nxt or {}).get("content")) if b.get("type") == "tool_result"}
                missing = [x for x in ids if x not in got]
                if missing:
                    raise Bad(f"messages.{i + 1}: `tool_use` ids were found without `tool_result` blocks immediately after: {missing[0]}")
        if m["role"] == "user":
            prev = msgs[i - 1] if i else None
            ids = {b.get("id") for b in blocks((prev or {}).get("content")) if b.get("type") == "tool_use"} if prev and prev["role"] == "assistant" else set()
            for j, b in enumerate(blocks(m.get("content"))):
                if b.get("type") == "tool_result" and b.get("tool_use_id") not in ids:
                    raise Bad(f"messages.{i}.content.{j}: unexpected `tool_use_id` found in `tool_result` blocks: {b.get('tool_use_id')}")
    # preserved thinking: a block from position i is bound to messages[:i]
    dropped, after_drop = [], False
    for i, m in enumerate(msgs):
        for j, b in enumerate(blocks(m.get("content"))):
            if b.get("type") not in ("thinking", "redacted_thinking"):
                continue
            h = unsign(b.get("signature") or "")
            if h is None:
                raise Bad(f"messages.{i}.content.{j}: Invalid `signature` in `thinking` block.")
            ok = (h == prefix_hash(body, i)) and not after_drop
            if not ok:
                path = f"messages.{i}.content.{j}"
                if binding == "drop_block":
                    dropped.append(path)
                    after_drop = True
                    continue
                if ENFORCE or binding == "error":
                    raise Bad(f"{path}: Invalid `signature` in `thinking` block. The block is bound to a different conversation. Remove the block, or set `thinking.block_binding.prefix_mismatch_behavior` to \"drop_block\". That setting requires the `thinking-binding-controls-2026-08-01` value in the `anthropic-beta` header.")
                dropped.append(path + " (allowed)")
    return dropped, notes


def to_openai(body: dict) -> dict:
    out = []
    if body.get("system"):
        out.append({"role": "system", "content": "\n\n".join(b.get("text", "") for b in blocks(body["system"]))})
    for m in body["messages"]:
        bl = blocks(m.get("content"))
        if m["role"] == "assistant":
            text = "".join(b.get("text", "") for b in bl if b.get("type") == "text")
            calls = [{"id": b["id"], "type": "function",
                      "function": {"name": b["name"], "arguments": json.dumps(b.get("input") or {})}}
                     for b in bl if b.get("type") == "tool_use"]
            msg = {"role": "assistant", "content": text or None}
            if calls:
                msg["tool_calls"] = calls
            out.append(msg)
        else:
            texts = []
            for b in bl:
                if b.get("type") == "tool_result":
                    c = b.get("content")
                    c = c if isinstance(c, str) else "".join(x.get("text", "") for x in c or [] if x.get("type") == "text")
                    out.append({"role": "tool", "tool_call_id": b["tool_use_id"], "content": c or "(empty)"})
                elif b.get("type") == "text":
                    texts.append(b["text"])
            if texts:
                out.append({"role": "user", "content": "\n\n".join(texts)})
    req = {"model": UP_MODEL, "messages": out, "max_tokens": min(int(body["max_tokens"]), 16000)}
    tools = [{"type": "function", "function": {"name": t["name"], "description": t.get("description", ""),
                                               "parameters": t.get("input_schema") or {"type": "object"}}}
             for t in body.get("tools") or []]
    if tools:
        req["tools"] = tools
        tc = (body.get("tool_choice") or {}).get("type", "auto")
        req["tool_choice"] = "none" if tc == "none" else "auto"
    return req


def upstream(req: dict) -> dict:
    data = json.dumps(req).encode()
    for attempt in range(8):
        r = urllib.request.Request(UP + "/chat/completions", data=data, method="POST",
                                   headers={"Authorization": f"Bearer {UP_KEY}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(r, timeout=900) as resp:
                return json.loads(resp.read())
        except urllib.error.HTTPError as e:
            if e.code not in (408, 429, 500, 502, 503, 504):
                raise RuntimeError(f"upstream {e.code}: {e.read()[:300]!r}")
        except OSError:
            pass
        time.sleep(min(60, 5 * 2 ** attempt))
    raise RuntimeError("upstream unavailable")


def to_anthropic(body: dict, reply: dict) -> dict:
    ch = reply["choices"][0]
    msg = ch["message"]
    content = [{"type": "thinking", "thinking": "", "signature": sign(prefix_hash(body, len(body["messages"])))}]
    text = re.sub(r"<think>.*?</think>", "", msg.get("content") or "", flags=re.S).strip()
    if text:
        content.append({"type": "text", "text": text})
    for c in msg.get("tool_calls") or []:
        try:
            args = json.loads(c["function"].get("arguments") or "{}")
        except ValueError:
            args = {}
        content.append({"type": "tool_use", "id": "toolu_" + uuid.uuid4().hex[:24],
                        "name": c["function"]["name"], "input": args if isinstance(args, dict) else {}})
    if len(content) == 1:
        content.append({"type": "text", "text": "(no output)"})
    stop = "tool_use" if any(b["type"] == "tool_use" for b in content) else \
        ("max_tokens" if ch.get("finish_reason") == "length" else "end_turn")
    u = reply.get("usage") or {}
    return {"id": "msg_" + uuid.uuid4().hex[:24], "type": "message", "role": "assistant",
            "model": "claude-opus-5-5", "content": content, "stop_reason": stop, "stop_sequence": None,
            "usage": {"input_tokens": u.get("prompt_tokens", 0), "output_tokens": u.get("completion_tokens", 0),
                      "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0}}


def sse(msg: dict):
    yield "message_start", {"type": "message_start", "message": {**msg, "content": [], "stop_reason": None,
                                                                  "usage": {**msg["usage"], "output_tokens": 0}}}
    for i, b in enumerate(msg["content"]):
        if b["type"] == "thinking":
            yield "content_block_start", {"type": "content_block_start", "index": i, "content_block": {"type": "thinking", "thinking": "", "signature": ""}}
            yield "content_block_delta", {"type": "content_block_delta", "index": i, "delta": {"type": "signature_delta", "signature": b["signature"]}}
        elif b["type"] == "text":
            yield "content_block_start", {"type": "content_block_start", "index": i, "content_block": {"type": "text", "text": ""}}
            yield "content_block_delta", {"type": "content_block_delta", "index": i, "delta": {"type": "text_delta", "text": b["text"]}}
        else:
            yield "content_block_start", {"type": "content_block_start", "index": i, "content_block": {"type": "tool_use", "id": b["id"], "name": b["name"], "input": {}}}
            yield "content_block_delta", {"type": "content_block_delta", "index": i, "delta": {"type": "input_json_delta", "partial_json": json.dumps(b["input"])}}
        yield "content_block_stop", {"type": "content_block_stop", "index": i}
    yield "message_delta", {"type": "message_delta", "delta": {"stop_reason": msg["stop_reason"], "stop_sequence": None},
                            "usage": {"output_tokens": msg["usage"]["output_tokens"]}}
    yield "message_stop", {"type": "message_stop"}


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        return

    def _json(self, status, obj):
        b = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        with _lock:
            _n[0] += 1
            n = _n[0]
        try:
            body = json.loads(raw)
        except ValueError:
            return self._json(400, {"type": "error", "error": {"type": "invalid_request_error", "message": "body is not JSON"}})
        if DUMP:
            os.makedirs(DUMP, exist_ok=True)
            with open(os.path.join(DUMP, f"{n:05d}.json"), "w") as f:
                json.dump(body, f)
        if "count_tokens" in self.path:
            return self._json(200, {"input_tokens": len(raw) // 4})
        rec = {"n": n, "msgs": len(body.get("messages") or []), "tools": len(body.get("tools") or []),
               "stream": bool(body.get("stream")), "thinking": body.get("thinking"),
               "params": sorted(k for k in body if k not in ("messages", "system", "tools"))}
        try:
            dropped, notes = check(body, self.headers)
        except Bad as e:
            rec.update(status=400, error=str(e)[:400])
            log(rec)
            return self._json(400, {"type": "error", "error": {"type": "invalid_request_error", "message": str(e)}})
        rec.update(dropped=dropped, notes=notes)
        t0 = time.time()
        try:
            msg = to_anthropic(body, upstream(to_openai(body)))
        except Exception as e:  # upstream trouble = a 529 overloaded, as the real API would say
            rec.update(status=529, error=str(e)[:300])
            log(rec)
            return self._json(529, {"type": "error", "error": {"type": "overloaded_error", "message": "Overloaded"}})
        rec.update(status=200, secs=round(time.time() - t0, 1), stop=msg["stop_reason"],
                   blocks=[b["type"] for b in msg["content"]])
        log(rec)
        if not body.get("stream"):
            return self._json(200, msg)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()
        for ev, data in sse(msg):
            self.wfile.write(f"event: {ev}\ndata: {json.dumps(data)}\n\n".encode())
            self.wfile.flush()
        self.close_connection = True


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


if __name__ == "__main__":
    port = int(os.environ.get("MOCK_PORT", "4100"))
    log({"start": f"opus mock on 127.0.0.1:{port} -> {UP_MODEL}", "enforce": ENFORCE})
    Server(("127.0.0.1", port), Handler).serve_forever()
