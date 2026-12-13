# Copyright 2026 ple-sitecheck authors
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

"""SELF_CHECK: the task's hard gates, measured by the model's own code, enforced before the finish.

Tasks graded by checks put gates in front of the score: one hard clash, one unserved consumer, one file of the
wrong format, and the rest of the work counts for nothing. The harness cannot know a task's gates, and the model
tends to hand in without measuring them. So the model must keep a self-check file: one row per hard constraint of
the brief, with the value its own script measured on the delivered files, the limit, and pass or fail. When the
model says it is done, the harness reads the file and sends the model back while

  - the file does not exist, is not JSON, or lists no check (and gives no reason why the brief has none),
  - a row is not met or carries no measured value,
  - a deliverable was written after the file (the numbers describe an older version),

for SELF_CHECK_ROUNDS rounds at most; then the run finishes with what there is. The harness also refuses, as
CORRUPT, a data deliverable whose bytes are a Python script or do not start as its format does (format_finding).

Everything here is general: no task content, no constraint names, no branch on the task.
Switches: SELF_CHECK (off unless "1"), SELF_CHECK_ROUNDS (3), SELF_CHECK_PATH (/tmp/harness_selfcheck.json).
"""

from __future__ import annotations

import ast
import dataclasses
import json
import os
import shlex
from typing import Any

ENABLED = os.environ.get("SELF_CHECK", "0") == "1"
ROUNDS = int(os.environ.get("SELF_CHECK_ROUNDS", "3"))
PATH = os.environ.get("SELF_CHECK_PATH", "/tmp/harness_selfcheck.json")
MIN_MINUTES = int(os.environ.get("SELF_CHECK_MIN_MINUTES", "15"))
MAX_ROWS_SHOWN = 12

RULES = """
## Hard gates: the self-check file `{path}` (the harness reads it before it lets you finish)
A deliverable that breaks one hard constraint of the brief scores zero, however good the rest is. So:
1. List every constraint the brief says is checked mechanically or must hold: zero clashes or overlaps, connectivity, \
coverage or served share, clearances and separations, capacity or utilisation limits, required counts, run time, \
file format, schema and naming rules.
2. Write one script (keep it, for example `/tmp/selfcheck.py`) that MEASURES each of them on the delivered files \
themselves: it opens the final file (when the deliverable is a script, it runs that script the way the brief says the \
grader will, and measures what it writes), and computes each value with code. For geometry: build the solids or \
boxes of all elements and count the pairwise intersections between everything that must not collide; compute the \
served length, distance or share for everything that must be reached. Never write a value you did not compute.
3. The script writes `{path}` as JSON: {{"checks": [{{"constraint": "utilisation of every member", \
"source": "brief, Constraints", "measured": 0.93, "limit": "<= 1.0", "pass": true, "how": "max over the 41 members \
of the schedule"}}]}}. If the brief truly has no such constraint, write {{"checks": [], "no_hard_constraints": "why"}}.
4. Run it again after every change to a deliverable. When you answer without a tool call, the harness reads the \
file and sends you back while a row is not met, or while the file is older than a deliverable ({rounds} rounds at \
most)."""

STEPS = """Write a script that measures every hard constraint of the brief on the delivered files themselves (open \
the final file; when the deliverable is a script, run it the way the brief says the grader will and measure what it \
writes; for geometry count the pairwise intersections of everything that must not collide and compute the served \
share or distance of everything that must be reached). The script writes `{path}` as JSON: {{"checks": \
[{{"constraint": "...", "source": "where the brief states it", "measured": 0, "limit": "== 0", "pass": true, "how": \
"how it was computed"}}]}}; if the brief has no such constraint: {{"checks": [], "no_hard_constraints": "why"}}."""

PROMPTS = {
    "missing": "Before you finish: the self-check file `{path}` does not exist. ",
    "invalid": "Before you finish: the self-check file `{path}` cannot be read as the JSON the harness expects ({detail}). ",
    "empty": "Before you finish: the self-check file `{path}` lists no check and gives no `no_hard_constraints` reason. ",
}

FAILING = """Your own self-check (`{path}`) reports hard constraints that are NOT met:
{rows}

One failed hard gate zeroes the score of the whole deliverable, so this comes before any other improvement. Fix the \
deliverable (not the check), with the smallest change that removes the violation: find which elements cause it (print \
the worst offenders with code), move, shorten, split or re-route them, and measure again. Then re-run the check script \
so `{path}` is rewritten from the final files, and answer again. If a constraint cannot be met in the time left, get \
as close as you can and say so plainly in your summary."""

STALE = """Your self-check file `{path}` is older than these deliverables, so its numbers describe an earlier \
version: {files}. Re-run the check script on the files as they are now, fix whatever it reports as not met, and \
answer again."""

TAIL = " (self-check round {n} of {max})"


@dataclasses.dataclass
class Row:
  constraint: str
  measured: Any = None
  limit: Any = None
  passed: bool | None = None
  how: str = ""

  @property
  def met(self) -> bool:
    return self.passed is True and self.measured not in (None, "")

  def line(self) -> str:
    verdict = "not measured" if self.measured in (None, "") else ("no pass/fail given" if self.passed is None else "NOT met")
    text = f"{self.constraint[:160]}: measured {_short(self.measured)}, limit {_short(self.limit)} ({verdict})"
    return text + (f"; how: {self.how[:120]}" if self.how else "")


def _short(value: Any) -> str:
  text = json.dumps(value) if isinstance(value, (dict, list)) else str(value)
  return text if len(text) <= 80 else text[:77] + "..."


def read_bool(value: Any) -> bool | None:
  """True/False from the spellings a model writes; None when the value is no verdict."""
  if isinstance(value, bool):
    return value
  if isinstance(value, (int, float)):
    return bool(value) if value in (0, 1) else None
  text = str(value).strip().lower()
  if text in ("true", "pass", "passed", "yes", "ok", "met", "satisfied", "y"):
    return True
  if text in ("false", "fail", "failed", "no", "not met", "violated", "n"):
    return False
  return None


def _first(item: dict[str, Any], *keys: str) -> Any:
  lowered = {str(k).strip().lower(): v for k, v in item.items()}
  for key in keys:
    if key in lowered:
      return lowered[key]
  return None


def parse(data: bytes) -> tuple[list[Row], str, str]:
  """(rows, reason given for having no hard constraint, error) from the file's bytes."""
  try:
    doc = json.loads(data.decode("utf-8", "replace"))
  except ValueError as exc:
    return [], "", f"not valid JSON: {str(exc)[:120]}"
  reason = ""
  if isinstance(doc, dict):
    reason = str(_first(doc, "no_hard_constraints", "none", "no_constraints") or "").strip()
    items = _first(doc, "checks", "constraints", "rows", "results")
    if items is None and not reason:
      return [], "", "the top-level object has no `checks` list"
    items = items or []
  else:
    items = doc
  if not isinstance(items, list):
    return [], reason, "`checks` is not a list"
  rows = []
  for item in items:
    if not isinstance(item, dict):
      return [], reason, "an entry of `checks` is not an object"
    name = _first(item, "constraint", "name", "check", "requirement", "id", "description")
    verdict = _first(item, "pass", "passed", "ok", "met", "satisfied", "status", "result")
    rows.append(Row(
        constraint=str(name if name is not None else "(unnamed constraint)"),
        measured=_first(item, "measured", "value", "actual", "computed"),
        limit=_first(item, "limit", "required", "threshold", "target", "expected"),
        passed=read_bool(verdict) if verdict is not None else None,
        how=str(_first(item, "how", "method", "computed_by") or ""),
    ))
  return rows, reason, ""


def stat_command(paths: list[str]) -> str:
  """One shell command that prints `mtime path` for each existing path."""
  return "stat -c '%Y %n' -- " + " ".join(shlex.quote(p) for p in paths) + " 2>/dev/null; true"


def stale(stat_output: str, check_path: str, deliverables: list[str]) -> list[str]:
  """Deliverables written after the self-check file, from stat_command()'s output."""
  times: dict[str, int] = {}
  for line in (stat_output or "").splitlines():
    stamp, _, path = line.strip().partition(" ")
    if stamp.isdigit() and path:
      times[path] = int(stamp)
  if check_path not in times:
    return []
  return [p for p in deliverables if times.get(p, 0) > times[check_path]]


def assess(data: bytes | None, newer: list[str] | None = None) -> tuple[str, list[str], int]:
  """(state, detail lines, number of rows): state is ok, missing, invalid, empty, failing or stale."""
  if data is None or not data.strip():
    return "missing", [], 0
  rows, reason, error = parse(data)
  if error:
    return "invalid", [error], 0
  if not rows:
    return ("ok", [f"no hard constraint: {reason[:200]}"], 0) if reason else ("empty", [], 0)
  unmet = [r for r in rows if not r.met]
  if unmet:
    return "failing", [r.line() for r in unmet], len(rows)
  if newer:
    return "stale", list(newer), len(rows)
  return "ok", [], len(rows)


def rules(path: str = "", rounds: int | None = None) -> str:
  """The self-check paragraph of the opening message."""
  return RULES.format(path=path or PATH, rounds=ROUNDS if rounds is None else rounds)


def prompt(state: str, lines: list[str], n: int, max_rounds: int, requirements: list[str] | None = None,
           path: str = "") -> str:
  """What the model is told when the harness does not let it finish."""
  path = path or PATH
  tail = TAIL.format(n=n, max=max_rounds)
  if state == "failing":
    shown = "\n".join(f"- {l}" for l in lines[:MAX_ROWS_SHOWN])
    if len(lines) > MAX_ROWS_SHOWN:
      shown += f"\n- ... and {len(lines) - MAX_ROWS_SHOWN} more"
    return FAILING.format(path=path, rows=shown) + tail
  if state == "stale":
    return STALE.format(path=path, files=", ".join(f"`{l}`" for l in lines[:8])) + tail
  text = PROMPTS.get(state, PROMPTS["missing"]).format(path=path, detail="; ".join(lines)[:200])
  text += STEPS.format(path=path)
  if requirements:
    text += "\nRequirements the checklist took from the brief (measure each one that is a hard constraint):\n" + "\n".join(
        f"- {r}" for r in requirements[:15])
  return text + "\nRun it, fix whatever is not met, run it again, then answer." + tail


# ---------------------------------------------------------------------------
# The format gate: a data deliverable must be data of its format.
SCRIPT_EXTS = {"py", "md", "txt", "rst", "html", "htm", "ipynb", "sh", "tex", ""}
MAGIC = {
    "png": (b"\x89PNG",), "jpg": (b"\xff\xd8",), "jpeg": (b"\xff\xd8",), "gif": (b"GIF8",), "pdf": (b"%PDF",),
    "ifc": (b"ISO-10303-21",), "step": (b"ISO-10303-21",), "stp": (b"ISO-10303-21",),
    "zip": (b"PK",), "xlsx": (b"PK",), "xlsm": (b"PK",), "docx": (b"PK",), "pptx": (b"PK",), "dwg": (b"AC10",),
}


def ext_of(path: str) -> str:
  name = path.rsplit("/", 1)[-1]
  return name.rsplit(".", 1)[-1].lower() if "." in name else ""


def looks_like_python(data: bytes) -> bool:
  """Whether the bytes are a Python script (imports or definitions at the top level)."""
  head = data[:200_000]
  if b"\0" in head:
    return False
  try:
    text = head.decode("utf-8")
  except UnicodeDecodeError:
    return False
  if len([l for l in text.splitlines() if l.strip()]) < 3:
    return False
  if text.startswith("#!") and "python" in text.splitlines()[0]:
    return True
  if len(data) > len(head):
    text = text.rsplit("\n", 1)[0]
  try:
    tree = ast.parse(text)
  except (SyntaxError, ValueError, RecursionError, MemoryError):
    return False
  return any(isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.ClassDef)) for node in tree.body)


def format_finding(label: str, path: str, data: bytes) -> str:
  """A CORRUPT finding when a data deliverable holds a script or does not start as its format does, else ""."""
  ext = ext_of(path)
  if ext in SCRIPT_EXTS or not data:
    return ""
  if looks_like_python(data):
    return (
        f"CORRUPT: {label} holds Python source, not {ext} data. The brief asks for the {ext} file itself at this path:"
        " run the script, write its result here with a library for the format, and keep the script somewhere else"
    )
  magic = MAGIC.get(ext)
  if magic and not data.lstrip()[:16].startswith(magic):
    return (
        f"CORRUPT: {label} is not a {ext} file: it starts with {bytes(data[:12])!r} where a {ext} file starts with"
        f" {magic[0]!r}. A grader that opens it by its format fails; write it with a library for that format"
    )
  return ""
