# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Model loop for any OpenAI-compatible endpoint (the engine under harness.py).

Adapted from `sample_submissions/custom-openai/serve.py` of
https://github.com/google-research/ple (Copyright 2026 Google LLC, Apache-2.0).
Modifications for the ple-sitecheck harness (also Apache-2.0):

- The system prompt and the opening user messages are supplied by the caller
  (`Agent(session, system=..., opening=..., hooks=...)`), so `harness.py` can
  put the file inventory, tooling probe and deliverable checklist in front of
  the model.
- `Hooks.on_final(text)` runs when the model answers without a tool call. It
  may return a user message (verification findings, review request) that sends
  the model back to work instead of finishing.
- `Hooks.final_prompt(why)` replaces the wrap-up prompt, and
  `Hooks.after_tools(turn)` can append a note to the newest tool result.
- `MAX_TURNS` caps model turns (cost control); `one_shot()` makes a single
  tool-free call (used for the checklist refinement).
- When `MODEL_BASE_URL` is unset but `GOOGLE_GEMINI_BASE_URL` is, the client
  targets the Gemini OpenAI-compatible endpoint (`/v1beta/openai`), so a
  `gemini/<model>` entry run outside the kit works too.

Connects to `MODEL_BASE_URL` using `MODEL_API_KEY` and `MODEL_NAME`. The model
works in the task container through four built-in tools (`bash`, `read_file`,
`write_file`, `edit_file`) plus the task's own MCP tools, and finishes when it
provides a complete answer without calling a tool. That answer becomes the final
message. Calls go to the Chat Completions API, or to the Responses API for
OpenAI's GPT-6 models (`RESPONSES_MODELS`).

Optional environment variables: `MAX_OUTPUT_TOKENS` (default `32000`),
`COMPACT_AT_TOKENS` (default `150000`), `REASONING_EFFORT` (default `max`
for Claude, GLM, GPT-6 and DeepSeek-V4, `high` for other models),
`MAX_TURNS` (default `160`), `TOOL_RESULT_CHARS` (default `24000`),
`RETRY_WAITS` (default `5,15,30,60,120`), `RETRY_CAP_SEC` (default `120`),
`RETRY_BUDGET_SEC` (default `0`: wait for the task's whole time budget;
`3600` for Claude, whose timed-out calls are billed),
`MIN_CALL_INTERVAL_SEC` (default `0`).

- Rate limits and outages (408/409/429/5xx, dropped streams) are waited out
  for as long as the task has time (`retry_wait()`, `Retry-After` honoured);
  the loop never ends a task because the endpoint was busy. A request the
  endpoint refuses outright ends the loop with `Agent.failure` set and the
  fallback final message, so the harness can still verify files and summarise.
"""

from __future__ import annotations

import asyncio
import json
import os
import posixpath
import random
import re
import sys
import time
import types
from typing import Any

import openai
import parsers
import taskbridge

try:  # the HTTP library under the openai SDK: httpx2 from SDK 3 on
  import httpx2 as httpx
except ImportError:  # pragma: no cover
  import httpx

MODEL = os.environ.get("MODEL_NAME", "")
# The model's highest reasoning level: max for Claude, GLM, GPT-6 and
# DeepSeek-V4, high for the others (Gemini refuses max). REASONING_EFFORT
# overrides it.
MAX_EFFORT_MODELS = ("claude", "glm", "gpt-6", "deepseek-v4")
EFFORT = os.environ.get("REASONING_EFFORT") or (
    "max" if any(m in MODEL.lower() for m in MAX_EFFORT_MODELS) else "high"
)
# THINK_GUARD: a turn that ends at the output limit with no visible text and no
# tool call spent the whole limit on hidden reasoning. The same call again ends
# the same way, so the next calls ask for one reasoning level less
# (EFFORT_LADDER) and the model is told to act with a tool call. The lower
# level is kept for THINK_GUARD_HOLD turns with tool calls, then the configured
# one returns. At the lowest level (or when the endpoint takes no level) the
# output limit is halved instead, down to THINK_GUARD_MIN_OUTPUT, so a turn
# that still only reasons costs less. Claude is handled separately (its
# thinking needs a larger limit, not a lower level).
THINK_GUARD = os.environ.get("THINK_GUARD", "1") == "1"
THINK_GUARD_HOLD = int(os.environ.get("THINK_GUARD_HOLD", "6"))
THINK_GUARD_MIN_OUTPUT = int(os.environ.get("THINK_GUARD_MIN_OUTPUT", "8000"))
EFFORT_LADDER = ("max", "xhigh", "high", "medium", "low")
THINK_GUARD_PROMPT = (
    "Your last reply used the whole {limit}-token output limit on hidden"
    " reasoning and produced no text and no tool call, so nothing happened."
    " Do not plan the whole task in your head. Take one small step now with a"
    " tool call: compute with bash, save findings to a notes file, and write"
    " each deliverable with write_file (long files in parts)."
)
# OpenAI's GPT-6 models only support function tools combined with
# reasoning_effort on the Responses API. Other models also switch to
# /v1/responses if /v1/chat/completions returns a 400 directing them there.
RESPONSES_MODELS = ("gpt-6",)
RESPONSES_ONLY = re.compile(
    r"/v1/responses|not supported.{0,80} in /v1/chat/completions"
)
# Claude reuses a cached prompt prefix only where a request marks one
# (marked()); other models cache on their own.
CACHE_MARK = "claude" in MODEL.lower()
COMPACT_AT_TOKENS = int(os.environ.get("COMPACT_AT_TOKENS", "150000"))
TOOL_RESULT_CHARS = int(os.environ.get("TOOL_RESULT_CHARS", "24000"))
MAX_TURNS = int(os.environ.get("MAX_TURNS", "160"))
# MCP tools are offered as functions up to this many characters of JSON in all
DIRECT_MCP_CHARS = 40_000
# functions one request may offer (OpenAI's limit), the built-in four included
MAX_TOOLS = 128
KEEP_RECENT_RESULTS = 12
FINISH_MARGIN_SEC = 180


def _int_list(text: str, default: tuple[int, ...]) -> tuple[int, ...]:
  try:
    values = tuple(int(x) for x in text.split(",") if x.strip())
  except ValueError:
    return default
  return values or default


# Retry schedule for 408/409/429/5xx and dropped streams: the listed waits
# first, then RETRY_CAP_SEC (with +-25% jitter) again and again while the task
# has time. A rate limit or an outage is waited out, never a reason to finish
# early: a failed call costs no tokens, and an unfinished task scores 0 anyway.
# RETRY_BUDGET_SEC (0 = no limit) caps the waiting of one call all the same.
# A Retry-After header, when the endpoint sends one, replaces the wait.
RETRY_WAITS = _int_list(os.environ.get("RETRY_WAITS", ""), (5, 15, 30, 60, 120))
RETRY_CAP_SEC = int(os.environ.get("RETRY_CAP_SEC", "120"))
# For Claude the default is an hour: a call that times out while the model
# thinks is billed for what it generated, and the seconds such a call ran count
# as waiting, so a call is not paid for more than two or three times.
RETRY_BUDGET_SEC = int(
    os.environ.get("RETRY_BUDGET_SEC")
    or ("3600" if "claude" in MODEL.lower() else "0")
)
# Seconds between the starts of two model calls (0 = none): on a per-minute
# token quota, pacing calls avoids a 429 on every second turn.
MIN_CALL_INTERVAL_SEC = float(os.environ.get("MIN_CALL_INTERVAL_SEC", "0"))
# A/B switches for small models (all off unless set):
# TEMPERATURE: sampling temperature sent with every call (unset = the
#   endpoint's default); dropped if the endpoint refuses the parameter.
# READ_REPEAT_CHARS: a second read_file of the same path comes back cut to
#   this many characters with a note to extract the needed part with python
#   instead (0 = every read returns the full clipped text).
# COMPACT_KEEP_OPENING: notes-compaction keeps the whole opening (instruction,
#   brief, checklist, inventory), not only the system prompt and instruction.
# Claude's 400 for a replayed thinking block whose conversation has changed
BOUND_THINKING = re.compile(
    r"Invalid `?signature`? in `?thinking`? block|bound to a different"
    r" conversation|thinking`? blocks?[^.]{0,80}cannot be modified",
    re.I,
)
# Claude counts thinking in max_tokens: the most one call may ask for, and the
# room a short tool-free call (one_shot) gets for thinking on top of its answer
CLAUDE_MAX_OUTPUT = 128_000
THINKING_ROOM = 12_000
# The most a thinking-only turn raises the output limit to: 128k tokens of
# silent thinking outlast MODEL_TIMEOUT_SEC and the proxy's 30 minutes.
CLAUDE_RAISED_OUTPUT = 96_000
# After two timeouts in a row Claude's output limit is halved, down to this.
TIMEOUT_MIN_OUTPUT = 16_000
# Claude's notes and wrap-up calls keep tool_choice auto (a change of
# tool_choice makes the request miss the cached conversation and pay for all
# of it again), so the prompt says what tool_choice none says elsewhere.
NO_TOOLS = " Do not call a tool in this reply: answer with text only."
# Hard dollar stop per task (0 = off). Once the calls of one task (the loop, the
# notes calls and every one_shot) have cost this much, no further model call is
# made: the loop ends as it does when the endpoint refuses a request, and the
# harness still verifies the files and writes the summary. The prices are US
# dollars per million tokens: uncached input, cache read, cache write, output
# (Claude Opus 5.5 by default; PRICE_PER_MTOK overrides them).
TASK_BUDGET_USD = float(os.environ.get("TASK_BUDGET_USD") or 0)


def _prices(text: str) -> tuple[float, float, float, float]:
  try:
    values = tuple(float(x) for x in text.split(","))
  except ValueError:
    values = ()
  return values if len(values) == 4 else (4.0, 0.2, 5.0, 20.0)


PRICE_PER_MTOK = _prices(os.environ.get("PRICE_PER_MTOK", ""))
TEMPERATURE = os.environ.get("TEMPERATURE", "")
READ_REPEAT_CHARS = int(os.environ.get("READ_REPEAT_CHARS", "0"))
COMPACT_KEEP_OPENING = os.environ.get("COMPACT_KEEP_OPENING", "0") == "1"
# How endpoints word an error saying the conversation no longer fits (xAI's:
# "maximum prompt length is N but the request contains M tokens"). OpenAI's
# error for too many tools ("'tools': array too long") does not match.
CONTEXT_FULL = re.compile(
    r"context.?(length|window|size|limit)|maximum context|too many"
    r" tokens|prompt is too long|maximum prompt length"
    r"|(input|prompt|request|messages?)\b[^.]{0,40}(too long|exceed)"
    r"|exceed[^.]{0,40}(token|context)",
    re.I,
)
# The context window and the prompt's share of it, as vLLM, OpenAI, Anthropic,
# Gemini and xAI word them in such an error.
WINDOW_RE = re.compile(
    r"maximum context length (?:is |of )?(\d+)"
    r"|context (?:window|length|size)(?: limit)?(?: is| of)? (\d+)"
    r"|tokens? > (\d+) maximum|maximum number of tokens allowed \((\d+)\)"
    r"|maximum prompt length is (\d+)",
    re.I,
)
PROMPT_RE = re.compile(
    r"(\d+) input tokens|(\d+) in the messages|prompt is too long: (\d+)"
    r"|input token count \((\d+)\)|request contains (\d+) tokens",
    re.I,
)
MIN_OUTPUT = 1024  # the fewest output tokens to ask for
# characters an unread tool result keeps, however full the context
UNREAD_KEEP = 600
# tokens left free in the window, since tokenizers count a little differently
CONTEXT_MARGIN = 1024
# How endpoints word an error refusing a parameter or value outright, unlike one
# that names a smaller maximum.
UNSUPPORTED = re.compile(
    r"unsupported|unrecogni[sz]ed|unknown|not supported|does not support|not"
    r" (allowed|permitted)"
    r"|extra (inputs|fields)|unexpected",
    re.I,
)
# The standard fields of a streamed tool call, of its function, and of a reply's
# delta. Any other field an endpoint sends goes back with the message: Gemini
# refuses a tool call without its thought signature, which comes in the call's
# extra_content.
CALL_FIELDS = {"index", "id", "type", "function"}
FUNCTION_FIELDS = {"name", "arguments"}
DELTA_FIELDS = {
    "role",
    "content",
    "tool_calls",
    "function_call",
    "refusal",
    "audio",
    "annotations",
    "reasoning_content",
    "reasoning",
}

def _endpoint() -> tuple[str | None, str]:
  """Returns the (base_url, api_key) the client uses.

  `MODEL_BASE_URL`/`MODEL_API_KEY` (set by the evaluator and the kit for every
  model) win. Outside the kit, a Gemini AI Studio key alone also works through
  Gemini's OpenAI-compatible endpoint.
  """
  base = os.environ.get("MODEL_BASE_URL") or os.environ.get("OPENAI_BASE_URL")
  key = os.environ.get("MODEL_API_KEY") or os.environ.get("OPENAI_API_KEY")
  if not base and os.environ.get("GOOGLE_GEMINI_BASE_URL"):
    base = os.environ["GOOGLE_GEMINI_BASE_URL"].rstrip("/") + "/v1beta/openai"
    key = key or os.environ.get("GEMINI_API_KEY")
  return base, key or "none"


_BASE_URL, _API_KEY = _endpoint()
_last_call: list[float | None] = [None]  # start time of the newest model call
# Seconds a call may stay silent. Claude Opus 5.5 streams nothing while it
# thinks (its thinking text is omitted), so a long thinking phase must not be
# cut and paid for again: just under the egress proxy's 30-minute idle limit.
MODEL_TIMEOUT_SEC = float(
    os.environ.get("MODEL_TIMEOUT_SEC") or ("1700" if CACHE_MARK else "900")
)
client = openai.AsyncOpenAI(
    base_url=_BASE_URL,
    api_key=_API_KEY,
    max_retries=0,
    timeout=MODEL_TIMEOUT_SEC,
)

MCP_DIRECT = """

The task also offers its own tools (the functions named <server>__<tool>)."""

MCP_CATALOG = """

The task also offers its own tools, listed below by server. Call mcp_find to see a tool's parameters, then mcp_call \
to run it.
{catalog}"""

SUMMARY_PROMPT = """The conversation is getting long, so the earlier turns will be removed. Write notes that let you \
continue without them: what the task requires, what you found in the files, every file you created or changed (with \
its path and state), the numbers and decisions so far, and what remains to do. Be specific."""


def tool(
    name: str, description: str, required: list[str], **properties: Any
) -> dict[str, Any]:
  """Builds an OpenAI function-tool definition dictionary.

  Args:
    name: Tool function name.
    description: Human-readable tool description.
    required: List of required parameter names.
    **properties: Parameter JSON Schema definitions keyed by parameter name.

  Returns:
    An OpenAI function-tool specification dictionary.
  """
  return {
      "type": "function",
      "function": {
          "name": name,
          "description": description,
          "parameters": {
              "type": "object",
              "properties": properties,
              "required": required,
          },
      },
  }


TOOLS = [
    tool(
        "bash",
        "Run a bash command in the task container and return its exit code and"
        " output. Each call starts a new shell in the working directory: only"
        " files persist between calls.",
        ["command"],
        command={"type": "string"},
        timeout_sec={
            "type": "integer",
            "description": (
                "Stop the command after this many seconds (default 120)."
            ),
        },
    ),
    tool(
        "read_file",
        "Read a file from the task container. Text files come back as text;"
        " pdf/docx/xlsx/pptx come back as extracted text and tables, ifc/dxf"
        " as a structured summary (use python3 in bash for the full data).",
        ["path"],
        path={"type": "string"},
    ),
    tool(
        "write_file",
        "Create or overwrite a file in the task container; parent directories"
        " are created.",
        ["path", "content"],
        path={"type": "string"},
        content={"type": "string"},
        append={
            "type": "boolean",
            "description": (
                "Add to the end of the file instead (write a large file in"
                " parts)."
            ),
        },
    ),
    tool(
        "edit_file",
        "Replace exact text in a file. old_text must occur exactly once unless"
        " replace_all is true.",
        ["path", "old_text", "new_text"],
        path={"type": "string"},
        old_text={"type": "string"},
        new_text={"type": "string"},
        replace_all={"type": "boolean"},
    ),
]
# TOOLBOX_PY: offered only when the harness hands the agent a toolbox (toolbox.py)
TOOLBOX_TOOL = tool(
    "toolbox_py",
    "Run a Python script OUTSIDE the task container, in the harness's own"
    " interpreter, which has engineering libraries the container may lack"
    " (see the opening message). Files persist in the toolbox's working"
    " directory between calls. Returns the exit code and the output.",
    ["code"],
    code={"type": "string", "description": "Python source, run as a file."},
    inputs={
        "type": "array",
        "items": {"type": "string"},
        "description": (
            "Task-container paths to copy into the working directory first."
        ),
    },
    outputs={
        "type": "array",
        "items": {"type": "string"},
        "description": (
            "Files the code writes (relative to the working directory) to"
            " copy into the task's output folder when the script exits 0."
        ),
    },
    timeout_sec={
        "type": "integer",
        "description": "Stop the script after this many seconds.",
    },
)
MCP_TOOLS = [
    tool(
        "mcp_find",
        "Show the description and parameters of the task's own tools that match"
        " a query.",
        ["query"],
        query={
            "type": "string",
            "description": "A tool name, or words describing what you need.",
        },
    ),
    tool(
        "mcp_call",
        "Run one of the task's own tools.",
        ["tool", "arguments"],
        tool={"type": "string", "description": "The tool's name as listed."},
        arguments={"type": "object"},
    ),
]


def clip(text: str, limit: int = TOOL_RESULT_CHARS) -> str:
  """Truncates `text` in the middle if it exceeds `limit` characters.

  Args:
    text: String to clip.
    limit: Maximum character length before truncation.

  Returns:
    The original string if within `limit`, or a middle-truncated string.
  """
  if len(text) <= limit:
    return text
  head = limit * 2 // 3
  return (
      f"{text[:head]}\n[... {len(text) - limit} characters cut"
      f" ...]\n{text[-(limit - head):]}"
  )


def parse_arguments(call: dict[str, Any]) -> dict[str, Any] | str:
  """Parses a tool call's arguments into a dict or returns an error string.

  Rewrites `call["arguments"]` as canonical JSON (`"{}"` when invalid) because
  endpoints reject conversations containing malformed tool-call arguments.

  Args:
    call: Tool-call dictionary with an `arguments` JSON string field.

  Returns:
    The parsed arguments dictionary, or an error string for the model.
  """

  def reject(constant):
    raise ValueError(f"{constant} is not valid JSON")

  try:
    args = json.loads(call["arguments"] or "{}", parse_constant=reject)
    if not isinstance(args, dict):
      raise ValueError("the arguments must be a JSON object")
    call["arguments"] = (
        json.dumps(args, ensure_ascii=False)
        .encode("utf-8", "replace")
        .decode("utf-8")
    )
    return args
  except ValueError as exc:
    call["arguments"] = "{}"
    return (
        f"error: the arguments are not a valid JSON object ({exc}); send the"
        " call again"
    )


COMBINATORS = ("anyOf", "oneOf", "allOf")


def object_schema(schema: Any) -> dict[str, Any]:
  """Returns an MCP tool's input schema as a function's `parameters`.

  Claude refuses every request whose tools include a schema that is not an
  object (`input_schema.type`), which would end the task at its first call: a
  schema without that type gets it, and one that is no dictionary is replaced
  by an object without parameters.

  Args:
    schema: The tool's `inputSchema`, as the MCP server listed it.

  Returns:
    A JSON Schema of type `object`, without `$schema`.
  """
  if not isinstance(schema, dict):
    return {"type": "object", "properties": {}}
  out = {k: v for k, v in schema.items() if k not in ("$schema", *COMBINATORS)}
  if out.get("type") != "object":
    out["type"] = "object"
  if not isinstance(out.get("properties"), dict):
    out["properties"] = {}
  # Claude also refuses anyOf/oneOf/allOf at the top of a schema: the
  # parameters of their object variants are offered instead, none required
  # beyond what the schema itself requires
  for key in COMBINATORS:
    variants = schema.get(key)
    for variant in variants if isinstance(variants, list) else []:
      props = variant.get("properties") if isinstance(variant, dict) else None
      for name, spec in (props if isinstance(props, dict) else {}).items():
        out["properties"].setdefault(name, spec)
  return out


def unique_name(name: str, taken: Any) -> str:
  """Truncates `name` to 64 chars and appends `_2`, `_3`, ... if in `taken`.

  Args:
    name: Desired function name.
    taken: Collection or mapping of already-used function names.

  Returns:
    A unique function name of at most 64 characters.
  """
  candidate, n = name[:64], 1
  while candidate in taken:
    n += 1
    candidate = f"{name[:63 - len(str(n))]}_{n}"
  return candidate


def visible(text: str) -> str:
  """Strips `<think>...</think>` reasoning blocks from `text`.

  Args:
    text: Assistant response content string.

  Returns:
    The trimmed response text with inline `<think>` blocks removed.
  """
  # <think> (DeepSeek/GLM style), <thought> and <thinking> (Gemma leaks
  # them into content): none of it is an answer or belongs in the history
  return re.sub(
      r"<(think|thought|thinking)>.*?(</\1>|$)", "", text or "", flags=re.S
  ).strip()


def extra_fields(part: Any, known: set[str]) -> dict[str, Any]:
  """Extracts non-null extra fields from a streamed SDK object `part`.

  The OpenAI SDK stores undeclared provider fields in `part.model_extra`.

  Args:
    part: Streamed Pydantic model object (delta, tool call, or function).
    known: Set of standard field names to exclude.

  Returns:
    Dictionary of extra fields not in `known` whose values are not `None`.
  """
  fields = getattr(part, "model_extra", None) or {}
  return {k: v for k, v in fields.items() if k not in known and v is not None}


def merged(old: Any, new: Any, key: str = "") -> Any:
  """Merges a single delta's extra field value `new` into `old`.

  Merges dictionaries key-by-key, concatenates lists, and replaces scalars.
  Delegates `thinking_blocks` lists to `thinking_blocks()`.

  Args:
    old: Accumulated field value so far.
    new: Incoming delta field value.
    key: Field name being merged.

  Returns:
    The merged field value.
  """
  if key == "thinking_blocks" and isinstance(new, list):
    return thinking_blocks(old if isinstance(old, list) else [], new)
  if isinstance(old, dict) and isinstance(new, dict):
    return {**old, **{k: merged(old.get(k), v, k) for k, v in new.items()}}
  if isinstance(old, list) and isinstance(new, list):
    return old + new
  return new


def thinking_blocks(
    blocks: list[dict[str, Any]], new: list[Any]
) -> list[dict[str, Any]]:
  """Accumulates streamed Claude `thinking_blocks` deltas.

  Joins consecutive deltas into the current block until a `signature` closes it;
  redacted blocks (containing `data`) arrive whole and are kept separate.

  Args:
    blocks: Existing list of accumulated thinking blocks.
    new: New list of thinking block deltas from the stream chunk.

  Returns:
    Updated list of thinking block dictionaries.
  """
  out = [dict(b) for b in blocks]
  for b in new:
    if not isinstance(b, dict):
      continue
    last = out[-1] if out else None
    if (
        last is None
        or last.get("signature")
        or last.get("data")
        or b.get("data")
        or last.get("type") != b.get("type")
    ):
      out.append(dict(b))
      continue
    last["thinking"] = (last.get("thinking") or "") + (b.get("thinking") or "")
    if b.get("signature"):
      last["signature"] = b["signature"]
  return out


def signed(block: Any) -> bool:
  """Returns whether `block` has a `signature` or redacted `data` field.

  Args:
    block: Candidate thinking block dictionary.

  Returns:
    `True` if Claude will accept `block` in a subsequent turn, else `False`.
  """
  return isinstance(block, dict) and bool(
      block.get("signature") or block.get("data")
  )


def drop_thinking(
    message: dict[str, Any], unless: Any = lambda block: False
) -> dict[str, Any]:
  """Filters `thinking_blocks` in `message`, keeping blocks matching `unless`.

  Args:
    message: Assistant message dictionary to modify in place.
    unless: Predicate `unless(block)` returning `True` for blocks to keep.

  Returns:
    The modified `message` dictionary.
  """
  if isinstance(message.get("thinking_blocks"), list):
    message["thinking_blocks"] = [
        b for b in message["thinking_blocks"] if unless(b)
    ]
  fields = message.get("provider_specific_fields")
  if isinstance(fields, dict) and isinstance(
      fields.get("thinking_blocks"), list
  ):
    message["provider_specific_fields"] = {
        **fields,
        "thinking_blocks": [b for b in fields["thinking_blocks"] if unless(b)],
    }
  return message


def strip_thinking(messages: list[dict[str, Any]], start: int = 0) -> int:
  """Removes thinking blocks from `messages[start:]`; returns how many went.

  Claude Opus 5.5 (and other models with preserved thinking) binds each
  thinking block to the system prompt, the tools and every message before
  it. Once an earlier message is edited (an old tool result shortened, turns
  replaced by notes), every later block is refused with HTTP 400 on accounts
  the check is enforced for. Removing the trailing run of blocks, or all of
  them, is allowed: the model loses that reasoning, the request goes through.

  Args:
    messages: The conversation, changed in place.
    start: Index of the first edited message.

  Returns:
    The number of thinking blocks removed.
  """
  gone = 0
  for m in messages[max(0, start):]:
    if m.get("role") != "assistant":
      continue
    gone += len(m.get("thinking_blocks") or []) + len(
        (m.get("provider_specific_fields") or {}).get("thinking_blocks") or []
    )
    drop_thinking(m)
  return gone


def marked(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
  """Returns the messages a Chat Completions call sends.

  For Claude, this is a copy whose system prompt and newest message carry
  `cache_control` (2 of Claude's 4 cache breakpoints), so every turn reads the
  conversation so far from the cache instead of paying for all of it again.
  The stored conversation stays as it is.

  Args:
    messages: The conversation so far.

  Returns:
    `messages` itself for other models, or the marked copy for Claude.
  """
  if not CACHE_MARK:
    return messages
  out = list(messages)
  for i in {0, len(out) - 1}:
    m, content = out[i], out[i].get("content")
    if isinstance(content, str) and content:
      out[i] = {
          **m,
          "content": [{
              "type": "text",
              "text": content,
              "cache_control": {"type": "ephemeral"},
          }],
      }
    else:
      out[i] = {**m, "cache_control": {"type": "ephemeral"}}
  return out


def response_input(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
  """Converts Chat Completions messages into Responses API input items.

  Assistant turns produced by the Responses API are replayed using their saved
  output items (including encrypted reasoning). Each function call takes its id
  and name from the turn's stored tool call, and its arguments as
  `parse_arguments` rewrote them.

  Args:
    messages: Conversation messages in Chat Completions format.

  Returns:
    The `input` list for a Responses API call.
  """
  items = []
  for m in messages:
    if m["role"] == "tool":
      items.append({
          "type": "function_call_output",
          "call_id": m["tool_call_id"],
          "output": m["content"],
      })
    elif m["role"] != "assistant":
      items.append({"role": m["role"], "content": m["content"]})
    elif "output_items" in m:
      calls = iter(m.get("tool_calls") or [])
      for item in m["output_items"]:
        call = None
        if item.get("type") == "function_call":
          call = next(calls, None)
        if call:
          item = {
              **item,
              "call_id": call["id"],
              "name": call["function"]["name"],
              "arguments": call["function"]["arguments"],
          }
        items.append(item)
    else:
      if m.get("content"):
        items.append({"role": "assistant", "content": m["content"]})
      items += [
          {
              "type": "function_call",
              "call_id": c["id"],
              "name": c["function"]["name"],
              "arguments": c["function"]["arguments"],
          }
          for c in m.get("tool_calls") or []
      ]
  return items


def call_cost(usage: Any, cache_marked: bool | None = None) -> float:
  """Returns what one model call cost in US dollars (PRICE_PER_MTOK).

  `prompt_tokens` is the whole prompt, as LiteLLM reports it for Claude: the
  cache reads and cache writes are part of it. An endpoint that does not say
  how much it wrote to the cache (`cache_creation_input_tokens`) has its
  uncached input priced as written when the requests carry cache marks, since
  marked() puts a mark on the newest message: the estimate errs high, never low.

  Args:
    usage: A Chat Completions usage object, or None.
    cache_marked: Whether the requests carry cache marks (default: CACHE_MARK).

  Returns:
    The cost in dollars; 0.0 without usage.
  """
  if usage is None:
    return 0.0
  marks = CACHE_MARK if cache_marked is None else cache_marked
  details = getattr(usage, "prompt_tokens_details", None)

  def count(*values: Any) -> int:
    return next(
        (
            int(v)
            for v in values
            if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0
        ),
        0,
    )

  prompt = count(getattr(usage, "prompt_tokens", 0))
  read = min(prompt, count(
      getattr(details, "cached_tokens", 0),
      getattr(usage, "cache_read_input_tokens", 0),
  ))
  write = min(prompt - read, count(
      getattr(usage, "cache_creation_input_tokens", 0),
      getattr(details, "cache_creation_tokens", 0),
  ))
  plain = prompt - read - write
  if marks and not write:
    write, plain = plain, 0
  p_in, p_read, p_write, p_out = PRICE_PER_MTOK
  return (
      plain * p_in
      + read * p_read
      + write * p_write
      + count(getattr(usage, "completion_tokens", 0)) * p_out
  ) / 1e6


def spent(session: Any) -> float:
  """Dollars the model calls of this task have cost so far (call_cost)."""
  return float(getattr(session, "spent_usd", 0.0) or 0.0)


def over_budget(session: Any) -> bool:
  """Whether the task has used up TASK_BUDGET_USD (never when that is 0)."""
  return TASK_BUDGET_USD > 0 and spent(session) >= TASK_BUDGET_USD


def chat_usage(usage: Any) -> Any:
  """Returns Responses API `usage` in the shape `record` and `report` read.

  Args:
    usage: A Responses API usage object, or None.

  Returns:
    An object with `prompt_tokens`, `completion_tokens` and
    `prompt_tokens_details.cached_tokens`, as Chat Completions reports them, or
    None.
  """
  if usage is None:
    return None
  details = getattr(usage, "input_tokens_details", None)
  return types.SimpleNamespace(
      prompt_tokens=usage.input_tokens or 0,
      completion_tokens=usage.output_tokens or 0,
      prompt_tokens_details=types.SimpleNamespace(
          cached_tokens=getattr(details, "cached_tokens", 0) or 0
      ),
  )


class MCPServer(taskbridge.MCPClient):
  """Client wrapper for a single task MCP server and its discovered tools."""

  def __init__(self, session: taskbridge.Session, spec: dict[str, Any]):
    super().__init__(session, spec["url"], client="custom-harness")
    self.name = spec["name"]
    self.tools: list[dict[str, Any]] = []

  async def start(self) -> None:
    """Initializes the MCP session and fetches the server's tool list."""
    await self.initialize()
    self.tools = await self.list_tools()

  async def call(self, name: str, arguments: dict[str, Any]) -> str:
    """Calls tool `name` on the MCP server and formats the result as text.

    Args:
      name: Unprefixed MCP tool name on this server.
      arguments: Tool input arguments dictionary.

    Returns:
      Formatted text output (prefixed with `error: ` if `isError` is set).
    """
    result = await self.call_tool(name, arguments)
    parts = []
    content = (
        result.get("content") if isinstance(result.get("content"), list) else []
    )
    for item in content:
      kind = item.get("type") if isinstance(item, dict) else None
      if kind == "text":
        parts.append(str(item.get("text", "")))
      elif kind == "resource":
        parts.append(json.dumps(item.get("resource"))[:TOOL_RESULT_CHARS])
      elif kind == "resource_link":  # its uri, name and mimeType
        parts.append(json.dumps(item)[:TOOL_RESULT_CHARS])
      else:
        parts.append(f"[{kind or 'unknown'} content not shown]")
    if not parts and result.get("structuredContent") is not None:
      parts.append(json.dumps(result["structuredContent"]))
    text = "\n".join(parts) or "(no content)"
    return f"error: {text}" if result.get("isError") else text


class Reply:
  """Accumulates a streamed chat-completion response and its tool calls."""

  def __init__(self):
    self.text, self.reasoning, self.calls, self.usage, self.finish = (
        "",
        "",
        {},
        None,
        None,
    )
    self.extra = {}  # fields beyond DELTA_FIELDS, sent back with the message
    self._by_index, self._by_id, self._last = {}, {}, None

  def add_call(self, part: Any) -> None:
    """Adds one streamed tool-call delta to the accumulated calls.

    Groups deltas by `index`, or by `id` when an endpoint omits or reuses
    `index`. Deltas with neither continue the most recent call unless
    `_another_call` detects a new call boundary. Preserves provider-specific
    extra fields on both the call and its `function`.

    Args:
      part: Streamed tool-call delta object from a completion chunk.
    """
    index, call_id = (
        getattr(part, "index", None),
        getattr(part, "id", None) or "",
    )
    function = getattr(part, "function", None)
    name = (getattr(function, "name", None) or "") if function else ""
    key = self._by_index.get(index) if index is not None else None
    if (
        key is not None
        and call_id
        and self.calls[key]["id"] not in ("", call_id)
    ):
      key = None
    if (
        key is not None
        and not call_id
        and name
        and self._another_call(self.calls[key], name)
    ):
      key = None
    if key is None and call_id:
      key = self._by_id.get(call_id)
    if (
        key is None
        and index is None
        and not call_id
        and self._last is not None
        and not (name and self._another_call(self.calls[self._last], name))
    ):
      key = self._last
    if key is None:
      key = len(self.calls)
      self.calls[key] = {
          "id": "",
          "name": "",
          "arguments": "",
          "extra": {},
          "function_extra": {},
      }
    if index is not None:
      self._by_index[index] = key
    if call_id:
      self._by_id[call_id] = key
    call = self.calls[key]
    call["id"] = call["id"] or call_id
    call["name"] = call["name"] or name
    call["arguments"] += (
        (getattr(function, "arguments", None) or "") if function else ""
    )
    call["extra"] = merged(call["extra"], extra_fields(part, CALL_FIELDS))
    if function:
      call["function_extra"] = merged(
          call["function_extra"], extra_fields(function, FUNCTION_FIELDS)
      )
    self._last = key

  @staticmethod
  def _another_call(call: dict[str, Any], name: str) -> bool:
    """Checks whether a nameless-ID delta for `name` starts a new tool call.

    Returns `True` when `call` already has a function name and either `name`
    differs or `call["arguments"]` is already a complete JSON object.

    Args:
      call: Currently accumulating tool-call dictionary.
      name: Function name on the incoming delta.

    Returns:
      `True` if the delta begins a separate tool call, else `False`.
    """
    if not call["name"]:
      return False
    if name != call["name"]:
      return True
    try:
      return isinstance(json.loads(call["arguments"]), dict)
    except ValueError:
      return False

  def message(self) -> dict[str, Any]:
    """Builds the assistant message dict for the conversation history.

    Preserves provider-specific fields while stripping unsigned thinking blocks
    that Claude would reject.

    Returns:
      The formatted assistant message dictionary.
    """
    # thought blocks are dropped from the stored turn: they are not part of
    # the answer and would be re-read (and paid for) on every later call
    message = {**self.extra, "role": "assistant", "content": visible(self.text) or None}
    if self.calls:
      message["tool_calls"] = [
          {
              **c["extra"],
              "id": c["id"],
              "type": "function",
              "function": {
                  **c["function_extra"],
                  "name": c["name"],
                  "arguments": c["arguments"],
              },
          }
          for c in self.calls.values()
      ]
    if self.reasoning:
      message["reasoning_content"] = self.reasoning
    return drop_thinking(message, unless=signed)


class OutOfTime(Exception):  # pylint: disable=g-bad-exception-name
  """Raised when retrying a failed model call would exceed the time budget."""


class CutOff(asyncio.TimeoutError):  # pylint: disable=g-bad-exception-name
  """Raised when a streamed reply is cut off by its per-call deadline."""


class StreamBadRequest(openai.OpenAIError):  # pylint: disable=g-bad-exception-name
  """Raised when an SSE stream reports a non-retryable bad request error.

  OpenAI streams report errors via `type` and `code` strings (such as
  `invalid_request_error` or `context_length_exceeded`) instead of an HTTP 400
  status. Treating them as 400-equivalent allows `remedy()` to adjust the
  request rather than retrying it unchanged.
  """


# `type` or `code` values of an in-stream error that mark a bad request
BAD_REQUEST = frozenset({
    "invalid_request_error",
    "context_length_exceeded",
    "invalid_value",
    "invalid_prompt",
})


def stream_error(error: Any) -> openai.OpenAIError:
  """Classifies an in-stream error object as a bad request or a truncated stream.

  Args:
    error: Error object or dict reported inside an SSE stream.

  Returns:
    `StreamBadRequest` if the error type, code, or message indicates an invalid
    request or context overflow; otherwise `StreamCut` so the call is retried.
  """
  def field(name: str) -> Any:
    if isinstance(error, dict):
      return error.get(name)
    return getattr(error, name, None)

  message = str(field("message") or "")
  named = {field("type"), field("code")} & BAD_REQUEST
  if named or CONTEXT_FULL.search(message):
    return StreamBadRequest(message)
  return StreamCut(f"the stream reported an error: {message}")


class StreamCut(openai.OpenAIError):  # pylint: disable=g-bad-exception-name
  """Raised when an SSE stream ends before reporting a finish reason.

  Indicates a dropped connection, proxy timeout, or transient in-stream error.
  The partial response is discarded and the call is retried.
  """


class StreamTimeout(StreamCut):  # pylint: disable=g-bad-exception-name
  """Raised when a stream that had started went silent past the timeout."""


def timed_out(exc: BaseException) -> bool:
  """Whether a failed call ran into MODEL_TIMEOUT_SEC (and may be billed)."""
  return isinstance(exc, (openai.APITimeoutError, StreamTimeout))


def retry_after_of(exc: BaseException) -> float | None:
  """Seconds an endpoint asked us to wait (Retry-After header), if any."""
  response = getattr(exc, "response", None)
  headers = getattr(response, "headers", None)
  if not headers:
    return None
  value = headers.get("retry-after") or headers.get("Retry-After")
  if not value:
    return None
  try:
    seconds = float(str(value).strip())
  except ValueError:
    return None
  return seconds if 0 <= seconds <= 3600 else None


def retry_wait(attempt: int, retry_after: float | None = None) -> float:
  """The wait before retry number `attempt` (1-based).

  The scheduled waits come first, then RETRY_CAP_SEC with jitter. An endpoint's
  Retry-After, when given, replaces the schedule (plus a little slack, as a
  per-minute quota window rarely opens exactly on time).
  """
  if retry_after is not None:
    return min(float(RETRY_CAP_SEC) * 2, retry_after + 1.0)
  if attempt <= len(RETRY_WAITS):
    return float(RETRY_WAITS[attempt - 1])
  return RETRY_CAP_SEC * random.uniform(0.75, 1.25)


def retryable(exc: BaseException) -> bool:
  """Whether a failed model call is worth repeating unchanged."""
  if isinstance(exc, openai.APIStatusError):
    return exc.status_code in (408, 409, 429) or exc.status_code >= 500
  return isinstance(exc, (openai.APIError, StreamCut))


class Hooks:
  """Caller-supplied behaviour around the loop; every method is optional."""

  async def on_final(self, text: str, turn: int) -> str | None:
    """Called when the model answers without a tool call.

    Returns a user message to send the model back to work, or `None` to accept
    `text` as the final answer.
    """
    return None

  def final_prompt(self, why: str) -> str:
    """The wrap-up prompt when the harness must end the run."""
    return (
        f"{why} Stop working now and answer with your final summary: what you"
        " delivered, where, and the key results."
    )

  def after_tools(self, turn: int, left: float | None) -> str:
    """Text appended to the newest tool result (progress nudges)."""
    return ""

  async def checkpoint(self, turn: int, left: float | None) -> str:
    """Awaited after each turn's tool calls; text appended to the newest tool result (may read the task's files)."""
    return ""

  def on_tool(self, name: str, args: dict[str, Any], result: str) -> None:
    """Sees every tool call the model made, with its result (no reply)."""

  async def on_budget(self, turn: int) -> tuple[int, str | None]:
    """Called when the turn budget is used up.

    Returns (extra_turns, message): extra turns to grant and the user message
    that explains what to do with them, or (0, None) to wrap up now.
    """
    return 0, None


class Agent:
  """Manages the conversation, tool execution, and context compaction loop."""

  def __init__(
      self,
      session: taskbridge.Session,
      system: str,
      opening: list[dict[str, Any]],
      hooks: Hooks | None = None,
      max_turns: int = MAX_TURNS,
  ):
    self.session = session
    self.system = system
    self.opening = opening
    self.hooks = hooks or Hooks()
    self.max_turns = max_turns
    self.turn = 0
    self.tools = list(TOOLS)
    self.toolbox: Any = None  # TOOLBOX_PY: set by use_toolbox()
    self.mcp: dict[str, tuple[MCPServer, dict[str, Any]]] = {}
    self.messages: list[dict[str, Any]] = []
    self.prompt_tokens = 0
    # Each call asks for output_limit(): output_ceiling (MAX_OUTPUT_TOKENS,
    # lowered by shrink_output when the endpoint refuses that many), or less
    # when the context window has less room beside the prompt.
    self.output_ceiling = int(os.environ.get("MAX_OUTPUT_TOKENS", "32000"))
    self.context_window: int | None = None  # learned from a context-full error
    self.max_output = self.output_ceiling  # the limit the last call asked for
    # max_tokens once an endpoint refuses this one
    self.token_limit = "max_completion_tokens"
    # empty once an endpoint refuses it
    self.effort = {"reasoning_effort": EFFORT}
    # THINK_GUARD: turns whose whole output limit went to reasoning, and the
    # turns with tool calls left before the configured level returns
    self.think_exhausted = 0
    self.effort_hold = 0
    # sampling parameters (TEMPERATURE); emptied if an endpoint refuses them
    self.sampling: dict[str, Any] = {}
    temperature = os.environ.get("TEMPERATURE", TEMPERATURE)
    if temperature:
      try:
        self.sampling["temperature"] = float(temperature)
      except ValueError:
        pass
    # paths read with read_file so far, with the turn of the first read
    self.reads: dict[str, int] = {}
    # whether calls go to the Responses API rather than Chat Completions
    self.responses = MODEL.lower().startswith(RESPONSES_MODELS)
    self.finish_margin = FINISH_MARGIN_SEC
    self.retries = 0  # failed model calls that were retried
    self.ok_calls = 0  # model calls that returned a reply
    self.failure = ""  # why the loop ended without the model, if it did
    # Claude: False once the endpoint has refused a replayed thinking block.
    # New turns are then stored without their blocks, so the refusal (and the
    # rewrite of the whole prompt cache that follows it) cannot come back.
    self.keep_thinking = True
    self.timeouts = 0  # model calls in a row that timed out
    self.raise_output = True  # False once a timeout has lowered the limit
    # after a failed notes call: the prompt size at which compact() is tried
    # again (0 = at compact_at(), as usual)
    self.compact_after = 0

  def use_toolbox(self, box: Any) -> None:
    """Offers the `toolbox_py` tool, backed by `box` (a toolbox.Toolbox)."""
    if self.toolbox is None:
      self.tools.append(TOOLBOX_TOOL)
    self.toolbox = box

  async def run(self) -> str:
    """Runs the agent tool-calling loop until the task is complete.

    Returns:
      The final summary message produced by the agent.
    """
    mcp = await self.connect_mcp()
    left = self.session.time_left()
    # time kept for the final summary: FINISH_MARGIN_SEC, or a quarter of a
    # short task's time
    self.finish_margin = (
        FINISH_MARGIN_SEC
        if left is None
        else min(FINISH_MARGIN_SEC, max(left, 0) / 4)
    )
    self.messages = [
        {"role": "system", "content": self.system + mcp},
        *self.opening,
    ]
    # head: the text of an answer cut off at the output limit
    nudges, head = 0, ""
    while True:
      left = self.session.time_left()
      if left is not None and left < self.finish_margin:
        return await self.finish("Time is almost up.")
      if self.turn >= self.max_turns:
        extra, message = await self.hooks.on_budget(self.turn)
        if extra > 0 and message:
          self.max_turns += extra
          self.messages.append({"role": "user", "content": message})
        else:
          return await self.finish(
              f"You have used all {self.max_turns} model turns of the budget."
          )
      if over_budget(self.session):
        # the hard dollar stop: no summary call either, which would cost a
        # read (or, with tool_choice none, a rewrite) of the whole conversation
        self.failure = (
            f"the cost budget of this task (${TASK_BUDGET_USD:.2f}) was used"
            f" up after {self.turn} turns (${spent(self.session):.2f} spent)"
        )
        await self.session.log(f"model loop stopped: {self.failure}")
        return self.session.final_message
      self.turn += 1
      try:
        reply = await self.complete(head=head)
      except OutOfTime as exc:
        self.failure = f"the model endpoint kept failing until time ran out ({exc})"
        if not self.ok_calls:
          # it never answered once: a summary call would only burn the
          # seconds the harness needs to verify and mark the deliverables
          await self.session.log(f"model loop stopped: {self.failure}")
          return self.session.final_message
        return await self.finish(
            "Time is almost up, and the model is not answering."
        )
      # what it streamed is the answer if the summary call fails too
      except CutOff:
        return await self.finish("Time is almost up.")
      # a request the endpoint refuses outright (4xx that no remedy fixes) or
      # a retry budget used up: the loop cannot go on, but the run must still
      # end with a summary and whatever files exist
      except (openai.OpenAIError, StreamCut) as exc:
        self.failure = f"{type(exc).__name__}: {str(exc)[:300]}"
        await self.session.log(f"model loop stopped: {self.failure}")
        return self.session.final_message
      arguments = [parse_arguments(call) for call in reply.calls.values()]
      if visible(reply.text) or reply.calls:
        # A turn with neither (its output went to hidden reasoning, or a content
        # filter stopped it) is not sent back: endpoints refuse an assistant
        # message with null content and no tool calls.
        message = reply.message()
        self.messages.append(
            message if self.keep_thinking else drop_thinking(message)
        )
      text = visible(head + reply.text)
      if text:
        self.session.final_message = text
      if not reply.calls:
        if visible(reply.text) and reply.finish == "length":
          # cut off at the output limit: ask for the rest, and reset the
          # empty-turn count
          nudges, head = 0, head + reply.text
          self.messages.append({
              "role": "user",
              "content": (
                  f"Your reply was cut off at the {self.max_output}-token"
                  " output limit. Continue where it stopped, and put long"
                  " content in files with write_file rather than in a reply."
              ),
          })
          continue
        if visible(reply.text) or nudges >= 2:
          feedback = None
          left = self.session.time_left()
          if left is None or left > 2 * self.finish_margin:
            feedback = await self.hooks.on_final(
                text or self.session.final_message, self.turn
            )
          if feedback:
            nudges = 0
            self.messages.append({"role": "user", "content": feedback})
            continue
          return text or self.session.final_message
        nudges += 1  # only consecutive empty turns end the run
        if (
            CACHE_MARK
            and reply.finish == "length"
            and self.raise_output
            and self.output_ceiling < CLAUDE_RAISED_OUTPUT
        ):
          # Claude spent the whole output limit thinking: the same call again
          # would end the same way, so the next one gets twice the room (up to
          # what still arrives before the timeout)
          self.output_ceiling = min(
              2 * self.output_ceiling, CLAUDE_RAISED_OUTPUT
          )
          await self.session.log(
              f"turn {self.turn}: the output limit went to thinking; raised"
              f" to {self.output_ceiling} tokens"
          )
        if (
            THINK_GUARD
            and not CACHE_MARK
            and reply.finish == "length"
            and not reply.calls
        ):
          self.messages.append({
              "role": "user",
              "content": THINK_GUARD_PROMPT.format(limit=self.max_output),
          })
          await self.session.log(self.lower_effort())
          continue
        self.messages.append({
            "role": "user",
            "content": (
                "Continue the task; when it is done, answer with "
                "your summary of the deliverables."
            ),
        })
        continue
      nudges, head = 0, ""
      self.restore_effort()
      for call, args in zip(reply.calls.values(), arguments):
        result = (
            await self.run_tool(call["name"], args)
            if isinstance(args, dict)
            else args
        )
        if reply.finish == "length" and isinstance(args, str):
          result += (
              f" Your reply hit the {self.max_output}-token output limit; write"
              " large files in parts."
          )
        self.messages.append(
            {"role": "tool", "tool_call_id": call["id"], "content": result}
        )
        self.hooks.on_tool(
            call["name"], args if isinstance(args, dict) else {}, result
        )
      left = self.session.time_left()
      note = (
          f"\n[turn {self.turn} of {self.max_turns}"
          + (f", {int(left // 60)} minutes left]" if left is not None else "]")
      )
      self.messages[-1]["content"] += note + self.hooks.after_tools(
          self.turn, left
      )
      self.messages[-1]["content"] += await self.hooks.checkpoint(self.turn, left)
      if self.prompt_tokens > max(self.compact_at(), self.compact_after):
        await self.compact()

  async def finish(self, why: str) -> str:
    """Prompts the model for a final summary without tools when time is up.

    Args:
      why: Reason string prepended to the wrap-up prompt.

    Returns:
      The final summary text, falling back to `self.session.final_message`.
    """
    self.messages.append({
        "role": "user",
        "content": self.hooks.final_prompt(why) + (NO_TOOLS if CACHE_MARK else ""),
    })
    left = self.session.time_left()
    # the summary call gets taskbridge.time_share(left, 30) seconds, and at
    # least 5
    reserve = (
        0 if left is None else left - max(5, taskbridge.time_share(left, 30))
    )
    try:
      text = visible(
          (
              # a tool call in Claude's reply is not run: only its text counts
              await self.complete(
                  tool_choice="auto" if CACHE_MARK else "none",
                  reserve=reserve,
                  head="",
              )
          ).text
      )
    except (CutOff, openai.OpenAIError, OutOfTime):
      text = ""
    return text or self.session.final_message

  async def connect_mcp(self) -> str:
    """Connects to the task's MCP servers and registers their tools.

    Exposes a small set of MCP tools directly as OpenAI functions; for larger
    tool sets, lists their names in the system prompt and exposes `mcp_find`
    and `mcp_call`.

    Returns:
      The system-prompt section describing the available MCP tools.
    """
    for spec in self.session.mcp_servers:
      server = MCPServer(self.session, spec)
      try:
        await server.start()
      except (taskbridge.TaskError, RuntimeError, ValueError) as exc:
        await self.session.log(f"MCP server {server.name} unavailable: {exc}")
        continue
      for t in server.tools:
        name = re.sub(r"[^A-Za-z0-9_-]", "_", f"{server.name}__{t['name']}")
        self.mcp[unique_name(name, self.mcp)] = (server, t)
      await self.session.log(
          f"MCP server {server.name}: {len(server.tools)} tools"
      )
    if not self.mcp:
      return ""
    functions = [
        {
            "type": "function",
            "function": {
                "name": name,
                "description": (t.get("description") or t["name"])[:1024],
                "parameters": object_schema(t.get("inputSchema")),
            },
        }
        for name, (_, t) in self.mcp.items()
    ]
    if (
        len(json.dumps(functions)) <= DIRECT_MCP_CHARS
        and len(self.tools) + len(functions) <= MAX_TOOLS
    ):
      self.tools += functions
      return MCP_DIRECT
    self.tools += MCP_TOOLS
    servers: dict[str, list[str]] = {}
    for name, (server, _) in self.mcp.items():
      servers.setdefault(server.name, []).append(name)
    return MCP_CATALOG.format(
        catalog="\n".join(
            f"{s}: {', '.join(names)}" for s, names in servers.items()
        )
    )

  def find_mcp(self, query: str) -> str:
    """Finds MCP tools matching `query` and formats their schemas.

    Returns as many matching tool schemas as fit within `TOOL_RESULT_CHARS`
    (always at least one, without truncating any individual schema).

    Args:
      query: Tool name or search keywords.

    Returns:
      Formatted descriptions and JSON parameter schemas of matching tools.
    """
    words = [w for w in re.split(r"[^a-z0-9]+", query.lower()) if w]

    def score(item):
      name, (_, t) = item
      text = f"{name} {t.get('description') or ''}".lower()
      return (
          (query == name) * 100
          + sum(w in name.lower() for w in words) * 3
          + sum(w in text for w in words)
      )

    best = [
        item
        for item in sorted(self.mcp.items(), key=score, reverse=True)[:8]
        if score(item) > 0
    ]
    if not best:
      return (
          f"no tool matches {query!r}; the names are listed in the system"
          " prompt"
      )
    found = [
        f"{name}: {(t.get('description') or '')[:400]}\nparameters:"
        f" {json.dumps(t.get('inputSchema') or {})}"
        for name, (_, t) in best
    ]
    while len(found) > 1 and len("\n\n".join(found)) > TOOL_RESULT_CHARS:
      found.pop()
    return "\n\n".join(found)

  async def complete(
      self,
      tool_choice: str = "auto",
      reserve: float | None = None,
      head: str | None = None,
      retry_budget: float | None = None,
  ) -> Reply:
    """Streams one model completion with retries and context-limit recovery.

    Stops streaming `reserve` seconds before the task deadline. Automatically
    adapts token limit parameters, shrinks output ceilings, or compacts the
    conversation when the endpoint reports a context-length error.

    Args:
      tool_choice: OpenAI `tool_choice` value (`"auto"` or `"none"`).
      reserve: Seconds before the task deadline at which to cut off the call.
      head: Prefix text from a prior length-truncated reply, if continuing.

    Returns:
      The completed `Reply` object.

    Raises:
      OutOfTime: If a transient error occurs and there is not enough time left
        to wait and retry.
      CutOff: If the response is still streaming when `reserve` is reached.
      openai.APIError: If a non-retryable API error occurs or retries are
        exhausted.
      StreamCut: If every stream, retries included, ends without a finish
        reason.
    """
    reserve = self.finish_margin if reserve is None else reserve
    budget = RETRY_BUDGET_SEC if retry_budget is None else retry_budget
    attempt, waited = 0, 0.0
    while True:
      await self.pace()
      started = time.monotonic()
      try:
        reply = await self.stream(self.messages, tool_choice, reserve, head)
        if reply.finish is None:
          raise StreamCut("the stream ended without a finish reason")
        await self.record(reply)
        self.ok_calls += 1
        self.timeouts = 0
        if attempt:
          await self.session.log(
              f"model call succeeded after {attempt} retries ({waited:.0f}s"
              " waiting)"
          )
        return reply
      except openai.APIStatusError as exc:
        if exc.status_code == 400 and await self.remedy(str(exc)):
          continue
        if not retryable(exc):
          raise
        failure = exc
      except StreamBadRequest as exc:
        if await self.remedy(str(exc)):
          continue
        raise
      # a connection error, a timeout, or a stream that errored or ended early
      except (openai.APIError, StreamCut) as exc:
        failure = exc
      attempt += 1
      self.retries += 1
      if timed_out(failure):
        # the seconds a timed-out call ran count against the retry budget
        waited += time.monotonic() - started
        await self.after_timeout()
      else:
        self.timeouts = 0
      wait = retry_wait(attempt, retry_after_of(failure))
      status = getattr(failure, "status_code", None)
      what = (
          f"rate limited (HTTP {status})" if status == 429
          else f"model call failed (HTTP {status})" if status
          else "model call failed"
      )
      if budget and waited + wait > budget:
        await self.session.log(
            f"{what}: {str(failure)[:200]}; retry budget of {budget}s used up"
            f" after {attempt} attempts"
        )
        raise failure
      left = self.session.time_left()
      if left is not None and left - wait < reserve:
        await self.session.log(
            f"{what}: {str(failure)[:200]}; no time left to wait {wait:.0f}s"
            f" (attempt {attempt}, {waited:.0f}s waited)"
        )
        raise OutOfTime(str(failure)[:300]) from failure
      await self.session.log(
          f"{what}: {str(failure)[:200]}; attempt {attempt}, again in"
          f" {wait:.0f}s"
          + (f" ({int(left // 60)} min left)" if left is not None else "")
      )
      await asyncio.sleep(wait)
      waited += wait

  async def after_timeout(self) -> None:
    """Halves Claude's output limit once two calls in a row have timed out.

    The model was still thinking when the call was cut, and the same call
    would be cut (and billed) again: with half the room it ends at its output
    limit instead, which the loop handles. The limit is not raised again.
    """
    self.timeouts += 1
    if (
        not CACHE_MARK
        or self.timeouts < 2
        or self.output_ceiling <= TIMEOUT_MIN_OUTPUT
    ):
      return
    self.timeouts, self.raise_output = 0, False
    self.output_ceiling = max(TIMEOUT_MIN_OUTPUT, self.output_ceiling // 2)
    await self.session.log(
        "two model calls in a row timed out; the output limit is now"
        f" {self.output_ceiling} tokens"
    )

  async def pace(self) -> None:
    """Keeps MIN_CALL_INTERVAL_SEC between the starts of two model calls."""
    if MIN_CALL_INTERVAL_SEC > 0 and _last_call[0] is not None:
      gap = MIN_CALL_INTERVAL_SEC - (time.monotonic() - _last_call[0])
      left = self.session.time_left()
      if gap > 0 and (left is None or left - gap > self.finish_margin):
        await asyncio.sleep(gap)
    _last_call[0] = time.monotonic()

  async def remedy(self, error: str) -> bool:
    """Adjusts request parameters for the next call after a bad request.

    Args:
      error: The error message returned by a 400 response or stream failure.

    Returns:
      True if the request parameters were adjusted and the call can be retried.
    """
    if CONTEXT_FULL.search(error):
      # The conversation does not fit. Try in this order:
      # 1. fewer output tokens, when the error shows that alone makes room
      #    (restored as the prompt shrinks);
      # 2. compact() what the model has already read;
      # 3. fewer output tokens anyway, when the error did not give the
      #    prompt's size;
      # 4. cut_unread(), the tool results the model has not read yet.
      sent, measured = self.max_output, self.learn_context(error)
      if (
          measured
          and self.room() >= MIN_OUTPUT
          and self.output_limit() < sent
      ):
        return True
      return bool(
          await self.compact(force=True)
          or (not measured and self.output_limit() < sent)
          or self.cut_unread()
      )
    if BOUND_THINKING.search(error):
      # a thinking block bound to a conversation that has since changed: the
      # documented recovery is to send the history without thinking blocks
      gone = strip_thinking(self.messages)
      self.keep_thinking = False
      if gone:
        await self.session.log(
            "thinking: the endpoint refused a replayed block; dropped all"
            f" {gone}, and later turns are stored without theirs"
            f" ({error[:160]})"
        )
        return True
    return (
        self.use_responses(error)
        or self.use_max_tokens(error)
        or self.drop_effort(error)
        or self.drop_sampling(error)
        or self.shrink_output(error)
    )

  def drop_sampling(self, error: str) -> bool:
    """Stops sending the sampling parameters once an endpoint refuses one."""
    if not self.sampling or not any(k in error for k in self.sampling):
      return False
    self.sampling = {}
    return True

  def use_responses(self, error: str) -> bool:
    """Switches to the Responses API if a Chat Completions 400 points there.

    Args:
      error: Error message string from a 400 `APIStatusError`.

    Returns:
      `True` if calls now go to the Responses API.
    """
    if self.responses or not RESPONSES_ONLY.search(error):
      return False
    self.responses = True
    return True

  def use_max_tokens(self, error: str) -> bool:
    """Switches to `max_tokens` if `error` rejects `max_completion_tokens`.

    Args:
      error: Error message string from a 400 `APIStatusError`.

    Returns:
      `True` if the token limit parameter was switched to `max_tokens`.
    """
    if (
        self.token_limit != "max_completion_tokens"
        or "max_completion_tokens" not in error
        or not UNSUPPORTED.search(error)
    ):
      return False
    self.token_limit = "max_tokens"
    return True

  def lower_effort(self) -> str:
    """Reacts to a turn whose whole output limit went to hidden reasoning.

    Asks the next calls for one reasoning level less; at the lowest level, or
    when the endpoint takes no level, halves the output limit instead.

    Returns:
      The transcript line that says what changed, with the running count.
    """
    self.think_exhausted += 1
    self.effort_hold = THINK_GUARD_HOLD
    now = self.effort.get("reasoning_effort")
    what = "nothing left to lower"
    if now in EFFORT_LADDER and now != EFFORT_LADDER[-1]:
      lower = EFFORT_LADDER[EFFORT_LADDER.index(now) + 1]
      if lower == "xhigh":  # few endpoints know it
        lower = "high"
      self.effort = {"reasoning_effort": lower}
      what = f"reasoning_effort {now} -> {lower}"
    elif self.output_ceiling > THINK_GUARD_MIN_OUTPUT:
      before = self.output_ceiling
      self.output_ceiling = max(THINK_GUARD_MIN_OUTPUT, before // 2)
      what = f"output limit {before} -> {self.output_ceiling} tokens"
    return (
        f"reasoning guard: turn {self.turn} spent the whole"
        f" {self.max_output}-token output limit on reasoning, no text and no"
        f" tool call ({self.think_exhausted} so far); {what}"
    )

  def restore_effort(self) -> None:
    """Counts a turn with tool calls; returns to the configured level in time."""
    if self.effort_hold <= 0:
      return
    self.effort_hold -= 1
    if self.effort_hold == 0 and self.effort:
      self.effort = {"reasoning_effort": EFFORT}

  def drop_effort(self, error: str) -> bool:
    """Stops sending `reasoning_effort` once an endpoint refuses it.

    A model without reasoning, or a server that does not know the parameter,
    answers `400` naming it (`reasoning.effort` on the Responses API).

    Args:
      error: Error message string from a 400 `APIStatusError`.

    Returns:
      `True` if `reasoning_effort` was being sent and is now dropped.
    """
    if not self.effort or not re.search(r"reasoning[._]effort", error):
      return False
    self.effort = {}
    return True

  def shrink_output(self, error: str) -> bool:
    """Lowers `output_ceiling` when `error` indicates a smaller output limit.

    Args:
      error: Error message string from a 400 `APIStatusError`.

    Returns:
      `True` if `output_ceiling` was reduced, else `False`.
    """
    if UNSUPPORTED.search(error):
      return False
    limit = re.search(r"(\d+)\s*\(exclusive\)", error)
    stated = re.search(
        r"at most (\d+)|(\d+), which is the maximum|maximum (?:allowed"
        r" )?(?:number of )?(?:output|"
        r"completion) tokens (?:is |of )?(\d+)",
        error,
        re.I,
    )
    if limit:
      new = int(limit.group(1)) - 1
    elif stated:
      new = int(next(g for g in stated.groups() if g))
    elif re.search(
        r"max_?(completion_)?tokens|maxOutputTokens|output tokens", error, re.I
    ):
      new = self.max_output // 2
    else:
      return False
    if new >= self.max_output or new < MIN_OUTPUT:
      return False
    self.output_ceiling = new
    return True

  def learn_context(self, error: str) -> bool:
    """Extracts context window and prompt token counts from `error`.

    Args:
      error: Error message string from a context-length `APIStatusError`.

    Returns:
      `True` if both `context_window` and `prompt_tokens` are now known.
    """
    window, prompt = WINDOW_RE.search(error), PROMPT_RE.search(error)
    if window:
      self.context_window = int(next(g for g in window.groups() if g))
    if prompt:
      self.prompt_tokens = int(next(g for g in prompt.groups() if g))
    return bool(prompt and self.context_window)

  def room(self) -> int | None:
    """Returns remaining output token capacity in the known context window.

    Returns:
      Available tokens beside the prompt, or `None` if the window size is
      unknown.
    """
    return (
        self.context_window - self.prompt_tokens - CONTEXT_MARGIN
        if self.context_window
        else None
    )

  def output_limit(self) -> int:
    """Computes the max output tokens to request on the next completion call.

    Returns:
      `output_ceiling`, clamped down to `room()` when known (never below
      `MIN_OUTPUT`).
    """
    room = self.room()
    return (
        self.output_ceiling
        if room is None
        else max(MIN_OUTPUT, min(self.output_ceiling, room))
    )

  def compact_at(self) -> int:
    """Returns the prompt token threshold at which to trigger compaction.

    Returns:
      `COMPACT_AT_TOKENS`, or a lower threshold when the known context window
      requires more room for output.
    """
    if not self.context_window:
      return COMPACT_AT_TOKENS
    room = min(self.output_ceiling, self.context_window // 2)
    return max(
        self.context_window // 4,
        min(COMPACT_AT_TOKENS, self.context_window - room - CONTEXT_MARGIN),
    )

  def estimate_prompt_tokens(self) -> int:
    """Estimates prompt token count at four JSON characters per token.

    Skips `output_items`, which repeat a Responses API turn's text and calls
    plus encrypted reasoning whose length does not track its token count.

    Returns:
      Estimated number of tokens in `self.messages`.
    """
    return (
        sum(
            len(json.dumps({k: v for k, v in m.items() if k != "output_items"}))
            for m in self.messages
        )
        // 4
    )

  async def stream(
      self,
      messages: list[dict[str, Any]],
      tool_choice: str,
      reserve: float,
      head: str | None = None,
  ) -> Reply:
    """Streams a single chat completion call up to `reserve` seconds before end.

    If `head` is provided and the stream is cut off or cancelled, updates
    `self.session.final_message` with `visible(head + reply.text)`.

    Args:
      messages: Conversation message list to send.
      tool_choice: OpenAI `tool_choice` setting (`"auto"` or `"none"`).
      reserve: Seconds to hold back before the session deadline.
      head: Prefix text from an earlier truncated response, or `None`.

    Returns:
      The accumulated `Reply` instance.

    Raises:
      CutOff: If the stream times out at `left - reserve`.
      asyncio.CancelledError: If the task is cancelled during streaming.
    """
    left = self.session.time_left()
    self.max_output = self.output_limit()
    reply = Reply()

    async def read():
      if self.responses:
        await self.respond(reply, messages, tool_choice)
        return
      # an endpoint refuses tool_choice without tools: send neither when the
      # call offers none (one_shot)
      tooling = (
          {"tools": self.tools, "tool_choice": tool_choice}
          if self.tools
          else {}
      )
      stream = await client.chat.completions.create(
          model=MODEL,
          messages=marked(messages),
          **tooling,
          stream=True,
          stream_options={"include_usage": True},
          **self.effort,
          **self.sampling,
          **{self.token_limit: self.max_output},
      )
      async for chunk in stream:
        reply.usage = chunk.usage or reply.usage
        if not chunk.choices:
          continue
        delta = chunk.choices[0].delta
        reply.finish = chunk.choices[0].finish_reason or reply.finish
        reply.text += delta.content or ""
        reply.reasoning += (
            getattr(delta, "reasoning_content", None)
            or getattr(delta, "reasoning", None)
            or ""
        )
        reply.extra = merged(reply.extra, extra_fields(delta, DELTA_FIELDS))
        for part in delta.tool_calls or []:
          reply.add_call(part)

    try:
      await asyncio.wait_for(read(), None if left is None else left - reserve)
    except (asyncio.TimeoutError, asyncio.CancelledError) as exc:
      if head is not None:
        self.session.final_message = (
            visible(head + reply.text) or self.session.final_message
        )
      if isinstance(exc, asyncio.CancelledError):
        raise
      raise CutOff() from None
    except openai.APIError as exc:
      # the SDK raises an error sent inside a chat stream as an APIError
      said = {
          "message": getattr(exc, "message", None) or str(exc),
          "type": getattr(exc, "type", None),
          "code": getattr(exc, "code", None),
      }
      if isinstance(exc, openai.APIStatusError) or isinstance(
          stream_error(said), StreamCut
      ):
        raise
      raise StreamBadRequest(said["message"]) from exc
    except httpx.TimeoutException as exc:
      # the SDK wraps a timeout only until the response starts: one in the
      # middle of a stream arrives as httpx raised it
      raise StreamTimeout(
          f"the stream went silent ({type(exc).__name__})"
      ) from exc
    except httpx.TransportError as exc:
      raise StreamCut(
          f"the stream broke off ({type(exc).__name__}: {str(exc)[:120]})"
      ) from exc
    for n, call in reply.calls.items():
      call["id"] = call["id"] or f"call_{n}_{len(self.messages)}"
      # some open models leak chat-template tokens into it
      call["name"] = call["name"].split("<|")[0].strip()
    return reply

  async def respond(
      self, reply: Reply, messages: list[dict[str, Any]], tool_choice: str
  ) -> None:
    """Streams a single Responses API call into `reply`.

    Keeps the conversation in Chat Completions format and converts it on each
    call via `response_input`. Because `store=False`, each response's output
    items (including encrypted reasoning) are saved and echoed back on
    subsequent turns. If the stream ends before `response.completed` or
    `response.incomplete`, `reply.finish` remains `None` so the call is retried.

    Args:
      reply: The `Reply` to populate as events arrive.
      messages: Conversation message list to send.
      tool_choice: `"auto"` or `"none"`.

    Raises:
      StreamCut: If the stream reports a transient error.
      StreamBadRequest: If the stream reports a non-retryable bad request.
    """
    effort = self.effort.get("reasoning_effort")
    stream = await client.responses.create(
        model=MODEL,
        input=response_input(messages),
        tools=[
            {"type": "function", **t["function"], "strict": False}
            for t in self.tools
        ],
        tool_choice=tool_choice,
        stream=True,
        store=False,
        include=["reasoning.encrypted_content"],
        max_output_tokens=self.max_output,
        **({"reasoning": {"effort": effort}} if effort else {}),
    )
    async for event in stream:
      kind = getattr(event, "type", "")
      if kind == "response.output_text.delta":
        reply.text += event.delta or ""
      elif kind in ("error", "response.failed"):
        raise stream_error(
            getattr(getattr(event, "response", None), "error", None) or event
        )
      elif kind in ("response.completed", "response.incomplete"):
        done = event.response
        items = [i.model_dump(exclude_none=True) for i in done.output or []]
        reply.extra = {"output_items": items}
        reply.text = "".join(
            part.get("text", "")
            for item in items
            if item.get("type") == "message"
            for part in item.get("content") or []
            if part.get("type") == "output_text"
        )
        for item in items:
          if item.get("type") == "function_call":
            reply.calls[len(reply.calls)] = {
                "id": item.get("call_id") or "",
                "name": item.get("name") or "",
                "arguments": item.get("arguments") or "",
                "extra": {},
                "function_extra": {},
            }
        reply.usage = chat_usage(done.usage)
        reason = getattr(done.incomplete_details, "reason", None)
        if kind == "response.completed":
          reply.finish = "tool_calls" if reply.calls else "stop"
        else:
          reply.finish = reason if reason == "content_filter" else "length"

  async def record(self, reply: Reply) -> None:
    """Updates `prompt_tokens` from `reply` and reports token usage.

    Args:
      reply: Completed `Reply` from `stream()`.
    """
    if reply.usage is None:
      self.prompt_tokens = self.estimate_prompt_tokens()
      return
    self.prompt_tokens = reply.usage.prompt_tokens or 0
    await self.report(reply)

  async def report(self, reply: Reply) -> None:
    """Reports token usage from `reply` to the evaluator session if present.

    Args:
      reply: Completed `Reply` whose `usage` should be reported.
    """
    usage = reply.usage
    if usage is None:
      return
    cached = (
        getattr(
            getattr(usage, "prompt_tokens_details", None), "cached_tokens", 0
        )
        or 0
    )
    await self.session.usage(
        MODEL, usage.prompt_tokens or 0, usage.completion_tokens or 0, cached
    )
    if TASK_BUDGET_USD > 0:
      before = spent(self.session)
      after = before + call_cost(usage)
      self.session.spent_usd = after
      # one log line per quarter of the budget, not one per call
      if int(4 * after / TASK_BUDGET_USD) > int(4 * before / TASK_BUDGET_USD):
        await self.session.log(
            f"cost: ${after:.2f} of the task's ${TASK_BUDGET_USD:.2f} budget"
            f" spent at turn {self.turn}"
        )

  async def run_tool(self, name: str, args: dict[str, Any]) -> str:
    """Dispatches a tool call by `name` and returns its clipped text output.

    Args:
      name: Tool function name (`bash`, `read_file`, `write_file`, `edit_file`,
        `mcp_find`, `mcp_call`, or a direct MCP tool name).
      args: Parsed tool arguments dictionary.

    Returns:
      The tool output or error string.
    """
    await self.session.log(f"{name} {json.dumps(args)[:400]}")
    try:
      if name == "mcp_call":
        name, args = str(args.get("tool", "")), args.get("arguments") or {}
        args = json.loads(args) if isinstance(args, str) else args
        if name not in self.mcp:
          return f"error: no tool named {name!r}; use mcp_find"
      if name in self.mcp:
        server, t = self.mcp[name]
        return clip(await server.call(t["name"], args))
      if name == "mcp_find":
        return self.find_mcp(str(args.get("query", "")))
      handler = {
          "bash": self.bash,
          "read_file": self.read_file,
          "write_file": self.write_file,
          "edit_file": self.edit_file,
          **({"toolbox_py": self.toolbox_py} if self.toolbox else {}),
      }.get(name)
      return (
          clip(await handler(**args))
          if handler
          else f"error: there is no tool named {name}"
      )
    except taskbridge.TaskError as exc:
      return f"error: {exc}"
    except (
        AttributeError,
        KeyError,
        TypeError,
        ValueError,
        RuntimeError,
    ) as exc:
      return f"error: {type(exc).__name__}: {exc}"

  def path(self, path: str) -> str:
    """Resolves `path` relative to `self.session.workdir` if not absolute.

    Args:
      path: Absolute or workdir-relative file path.

    Returns:
      The resolved container path string.
    """
    return (
        path
        if path.startswith("/")
        else posixpath.join(self.session.workdir, path)
    )

  async def bash(self, command: str, timeout_sec: int = 120) -> str:
    """Executes `command` with bash in the task container.

    Args:
      command: Shell command string to run.
      timeout_sec: Timeout in seconds, cut to end before the time kept for the
        final summary.

    Returns:
      Formatted exit code and command output string.
    """
    cap = int(self.session.limits.get("exec_timeout_sec") or 600)
    left = self.session.time_left()
    if left is not None:
      cap = min(cap, max(1, int(left - self.finish_margin)))
    result = await self.session.exec(
        command, taskbridge.positive_int(timeout_sec, 120, cap)
    )
    note = " (timed out)" if result.get("timed_out") else ""
    return (
        "exit code"
        f" {result['exit_code']}{note}\n{result['output'] or '(no output)'}"
    )

  async def toolbox_py(
      self,
      code: str = "",
      inputs: list[str] | None = None,
      outputs: list[str] | None = None,
      timeout_sec: int | None = None,
  ) -> str:
    """Runs `code` in the harness's toolbox (TOOLBOX_PY; see toolbox.py).

    Args:
      code: Python source.
      inputs: Task-container paths copied into the toolbox first.
      outputs: Files of the toolbox's working directory copied back into the
        task's output folder after a clean exit.
      timeout_sec: Time limit, cut to end before the time kept for the final
        summary.

    Returns:
      Exit code, output and what was copied.
    """
    left = self.session.time_left()
    limit = taskbridge.positive_int(timeout_sec, 0) or None
    if left is not None:
      room = max(1, int(left - self.finish_margin))
      limit = min(limit or room, room, 600)
    return await self.toolbox.run(code, inputs, outputs, limit)

  async def read_file(self, path: str) -> str:
    """Reads a UTF-8 text file from `path` in the task container.

    Args:
      path: File path inside the task container.

    Returns:
      Decoded file contents, or a notice if the file is binary or empty.
    """
    full = self.path(path)
    data = await self.session.read_file(full)
    ext = parsers.ext_of(path)
    if ext in parsers.EXTRACT_EXTS:
      # documents, workbooks, drawings and models: extracted text, not bytes
      out = parsers.extract_text(path, data, TOOL_RESULT_CHARS)
    elif b"\0" in data[:8192] or data[:4] == b"%PDF":
      return (
          f"{path} is a binary file ({len(data)} bytes); inspect it with bash"
          " (python3, unzip -l, ...)"
      )
    else:
      out = data.decode("utf-8", "replace") or "(empty file)"
    first = self.reads.setdefault(full, self.turn)
    if READ_REPEAT_CHARS > 0 and first != self.turn and len(out) > READ_REPEAT_CHARS:
      # the model is reading the same file again (forgotten, or cut from the
      # context): the head only, and a pointer to targeted extraction
      return clip(out, READ_REPEAT_CHARS) + (
          f"\n[harness: you already read {path} in full at turn {first}; this"
          " repeat shows a short part only. Extract exactly what you need with"
          " python3 in bash (a page range, a sheet, a search for a term) and"
          " record it in your notes.]"
      )
    return out

  async def write_file(
      self, path: str, content: str, append: bool = False
  ) -> str:
    """Writes or appends `content` to `path` in the task container.

    Args:
      path: Destination file path inside the task container.
      content: Text content to write.
      append: Whether to append to the file instead of overwriting.

    Returns:
      Confirmation string with the resulting file size in bytes.
    """
    size = await self.session.write_file(
        self.path(path), content, append=bool(append)
    )
    return f"{path} now holds {size} bytes"

  async def edit_file(
      self, path: str, old_text: str, new_text: str, replace_all: bool = False
  ) -> str:
    """Replaces `old_text` with `new_text` in `path` inside the task container.

    Args:
      path: Target file path inside the task container.
      old_text: Substring to search for.
      new_text: Replacement string.
      replace_all: Whether to replace all occurrences instead of requiring one.

    Returns:
      Confirmation string or an error message if `old_text` is missing or
      ambiguous.
    """
    text = (await self.session.read_file(self.path(path))).decode("utf-8")
    count = text.count(old_text) if old_text else 0
    if count == 0:
      return f"error: old_text was not found in {path}"
    if count > 1 and not replace_all:
      return (
          f"error: old_text occurs {count} times in {path}; add context to make"
          " it unique, or set replace_all"
      )
    await self.session.write_file(
        self.path(path),
        text.replace(old_text, new_text, -1 if replace_all else 1),
    )
    return f"replaced {count if replace_all else 1} occurrence(s) in {path}"

  def unread(self) -> list[dict[str, Any]]:
    """Returns tool result messages appended after the last assistant turn.

    Returns:
      List of unread `"tool"` role message dictionaries.
    """
    last = max(
        (n for n, m in enumerate(self.messages) if m["role"] == "assistant"),
        default=0,
    )
    return [m for m in self.messages[last:] if m["role"] == "tool"]

  async def compact(self, force: bool = False) -> bool:
    """Compacts conversation history without modifying unread tool results.

    First truncates older read tool outputs (keeping `KEEP_RECENT_RESULTS`
    unless `force` is `True`). If that is insufficient, summarizes older turns
    via a model call. For Claude, thinking blocks after the first edited
    message are removed (strip_thinking): their signatures bind the turns
    before them, so a replayed block after an edit is refused with HTTP 400.

    Args:
      force: Whether compaction was triggered by a context-full error.

    Returns:
      `True` if any tool results were truncated or turns were summarized.
    """
    unread = {id(m) for m in self.unread()}
    results = [
        (n, m) for n, m in enumerate(self.messages) if m["role"] == "tool"
    ]
    # with `force`, the endpoint's own count of the prompt wins when it is
    # larger: the estimate can run low
    cuts, size = [], max(
        self.estimate_prompt_tokens(), self.prompt_tokens if force else 0
    )
    # Claude gets no piecemeal cuts: above the threshold they would edit the
    # history on every turn, and each edit rewrites the prompt cache from that
    # message on and costs the later thinking blocks. The notes replace the
    # older turns once instead.
    aged = [] if CACHE_MARK else results[:-KEEP_RECENT_RESULTS]
    for n, m in results if force else aged:
      if force and self.context_window and size <= self.compact_at():
        break
      if len(m["content"]) > 600 and id(m) not in unread:
        size -= (len(m["content"]) - 400) // 4
        m["content"] = (
            m["content"][:400]
            + "\n[... removed to save context; run the tool again if needed"
            " ...]"
        )
        cuts.append(n)
    if cuts:
      gone = strip_thinking(self.messages, min(cuts)) if CACHE_MARK else 0
      await self.session.log(
          f"context: cut {len(cuts)} old tool results"
          + (f", dropped {gone} later thinking blocks" if gone else "")
      )
      self.prompt_tokens = self.estimate_prompt_tokens()
      if (
          not force
          or not self.context_window
          or self.prompt_tokens <= self.compact_at()
      ):
        return True
    cut = len(self.messages) - 6
    # the kept turns must not start with tool results whose call was replaced by
    # the notes
    while cut > 3 and self.messages[cut]["role"] == "tool":
      cut -= 1
    # what stays in front of the notes: the system prompt and the instruction,
    # or (COMPACT_KEEP_OPENING) the whole opening with the brief, checklist and
    # inventory, which a small model loses otherwise
    keep = 1 + len(self.opening) if COMPACT_KEEP_OPENING else 2
    if cut < max(10, keep + 4):  # too few turns to be worth a notes call
      return bool(cuts)
    def later() -> bool:
      # a notes call that failed is a paid read of the whole conversation:
      # the next one waits until the prompt has grown by a fifth
      self.compact_after = int(
          1.2 * max(self.prompt_tokens, self.estimate_prompt_tokens())
      )
      return bool(cuts)

    try:
      notes = await self.stream(
          self.messages[:cut]
          + [{
              "role": "user",
              "content": SUMMARY_PROMPT + (NO_TOOLS if CACHE_MARK else ""),
          }],
          # a tool call in Claude's notes reply is not run: only its text counts
          "auto" if CACHE_MARK else "none",
          self.finish_margin,
      )
    except (openai.APIError, StreamCut, asyncio.TimeoutError) as exc:
      await self.session.log(
          f"context: notes failed ({str(exc)[:200] or 'out of time'})"
      )
      return later()
    await self.report(notes)
    if notes.finish is None:
      await self.session.log(
          "context: the notes were cut short, so the turns are kept"
      )
      return later()
    text = visible(notes.text)
    if not text:
      await self.session.log(
          "context: the notes came back empty, so the turns are kept"
      )
      return later()
    self.compact_after = 0
    if notes.finish == "length":
      text += "\n[the notes were cut off at the output limit]"
    self.messages = (
        self.messages[:keep]
        + [{
            "role": "user",
            "content": (
                "Your notes on the work so far (earlier "
                "turns were removed to save context):\n"
                + text
            ),
        }]
        + self.messages[cut:]
    )
    gone = strip_thinking(self.messages) if CACHE_MARK else 0
    await self.session.log(
        f"context: replaced {cut - keep} messages with notes"
        + (f", dropped {gone} thinking blocks" if gone else "")
    )
    self.prompt_tokens = self.estimate_prompt_tokens()
    return True

  def cut_unread(self) -> bool:
    """Truncates unread tool results as a last resort when context is full.

    Clips each unread tool output exceeding `2 * UNREAD_KEEP` to an equal share
    of the remaining context window (or halves it when the window size is
    unknown).

    Returns:
      `True` if at least one unread tool result was shortened, else `False`.
    """
    unread = [m for m in self.unread() if len(m["content"]) > 2 * UNREAD_KEEP]
    if not unread:
      return False
    share = None
    if self.context_window:
      rest = (
          self.estimate_prompt_tokens()
          - sum(len(m["content"]) for m in unread) // 4
      )
      share = (self.compact_at() - rest) * 4 // len(unread)
    for m in unread:
      size = len(m["content"])
      # a share within 100 characters of the size would barely shrink it
      keep = size // 2 if share is None or share >= size - 100 else share
      m["content"] = clip(m["content"], max(UNREAD_KEEP, keep))
    self.prompt_tokens = self.estimate_prompt_tokens()
    return True


async def one_shot(
    session: taskbridge.Session,
    system: str,
    user: str,
    max_tokens: int = 4000,
    reserve: float = 120,
    retry_budget: float = 300,
) -> str:
  """Makes one tool-free model call and returns its visible text.

  Shares the `Agent` machinery (streaming, retries, parameter remedies, usage
  reporting) with a throwaway conversation. Returns "" on failure or when
  there is no time for it.

  Args:
    session: Active task session (for usage reports and the deadline).
    system: System prompt.
    user: User message.
    max_tokens: Output token ceiling for this call.
    reserve: Seconds to keep before the deadline.
  """
  left = session.time_left()
  if left is not None and left < reserve + 30:
    return ""
  if over_budget(session):
    return ""
  agent = Agent(session, system, [{"role": "user", "content": user}])
  # Claude's thinking counts against the limit: without room for it, a short
  # answer comes back cut off or empty
  agent.output_ceiling = min(
      agent.output_ceiling, max_tokens + (THINKING_ROOM if CACHE_MARK else 0)
  )
  agent.messages = [
      {"role": "system", "content": system},
      {"role": "user", "content": user},
  ]
  agent.tools = []
  try:
    # an optional call: wait out a rate limit for a while, not for the task
    reply = await agent.complete(
        tool_choice="none", reserve=reserve, head="", retry_budget=retry_budget
    )
  except (CutOff, OutOfTime, openai.OpenAIError, StreamCut) as exc:
    await session.log(f"one_shot failed: {str(exc)[:200]}")
    return ""
  return visible(reply.text)
