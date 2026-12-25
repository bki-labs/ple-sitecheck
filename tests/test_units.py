# Copyright 2026 ple-sitecheck authors
# Licensed under the Apache License, Version 2.0; see LICENSE.

"""Unit regressions that need no server: thought-tag stripping, read_file on
documents, checklist paths from generic brief phrasing, retry schedule,
context budget, placeholder deliverables.

    python tests/test_units.py
"""

from __future__ import annotations

import asyncio
import io
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import checklist  # pylint: disable=g-import-not-at-top,wrong-import-position
import engine  # pylint: disable=g-import-not-at-top,wrong-import-position
import harness  # pylint: disable=g-import-not-at-top,wrong-import-position
import parsers  # pylint: disable=g-import-not-at-top,wrong-import-position
import triage  # pylint: disable=g-import-not-at-top,wrong-import-position
import verify  # pylint: disable=g-import-not-at-top,wrong-import-position

FAILS: list[str] = []


def check(cond: bool, what: str) -> None:
  print(("PASS: " if cond else "FAIL: ") + what)
  if not cond:
    FAILS.append(what)


class StubSession:
  """Just enough of taskbridge.Session for Agent.read_file."""

  def __init__(self, files: dict[str, bytes]):
    self.files = files
    self.workdir = "/app"
    self.limits = {}
    self.mcp_servers = []
    self.instruction = ""
    self.final_message = ""

  def time_left(self):
    return None

  async def log(self, text):
    pass

  async def read_file(self, path):
    return self.files[path]


def make_pdf() -> bytes:
  import pymupdf  # pylint: disable=g-import-not-at-top

  doc = pymupdf.open()
  page = doc.new_page()
  page.insert_text((72, 72), "Design criteria: basic wind speed 115 mph, exposure C.")
  page = doc.new_page()
  page.insert_text((72, 72), "Second page: roof dead load 20 psf.")
  return doc.tobytes()


def make_xlsx() -> bytes:
  import openpyxl  # pylint: disable=g-import-not-at-top

  wb = openpyxl.Workbook()
  ws = wb.active
  ws.title = "Loads"
  ws.append(["case", "kN"])
  ws.append(["G1", 20.0])
  buf = io.BytesIO()
  wb.save(buf)
  return buf.getvalue()


def make_docx() -> bytes:
  import docx  # pylint: disable=g-import-not-at-top

  d = docx.Document()
  d.add_paragraph("Memo body: the footing bears on stiff clay.")
  buf = io.BytesIO()
  d.save(buf)
  return buf.getvalue()


async def main() -> int:
  # these regressions pin the h8 behaviour; the h9 switches that change it have their own tests, not published
  harness.TURN_EXTEND_PROPORTIONAL = False
  verify.THIN_CHECK = False
  # 1. thought blocks never reach the answer or the stored history
  check(engine.visible("<thought>plan plan</thought>I'll read the criteria.") == "I'll read the criteria.", "visible() strips <thought>")
  check(engine.visible("<thinking>x</thinking>") == "", "visible() strips <thinking> to empty")
  check(engine.visible("<think>a</think>\n<thought>b</thought>answer") == "answer", "visible() strips mixed tags")
  check(engine.visible("<thought>unterminated...") == "", "visible() strips an unterminated thought")
  r = engine.Reply()
  r.text = "<thought>t</thought>done"
  check(r.message()["content"] == "done", "Reply.message() stores content without thoughts")

  # 2. read_file on documents returns extracted text, never raw bytes
  files = {
      "/app/spec.pdf": make_pdf(),
      "/app/big.pdf": make_pdf() + b"\n" * 3_000_000,
      "/app/loads.xlsx": make_xlsx(),
      "/app/memo.docx": make_docx(),
      "/app/notes.txt": b"plain text",
  }
  agent = engine.Agent(StubSession(files), "sys", [])
  out = await agent.read_file("spec.pdf")
  check("basic wind speed 115 mph" in out and "page 2 of 2" in out, "read_file(pdf) extracts page text")
  check("%PDF" not in out and "obj" not in out[:200], "read_file(pdf) returns no raw PDF bytes")
  out = await agent.read_file("big.pdf")
  check(len(out) <= engine.TOOL_RESULT_CHARS + 400 and "%PDF" not in out, "read_file(large pdf) is bounded")
  out = await agent.read_file("loads.xlsx")
  check("sheet 'Loads'" in out and "G1\t20" in out, "read_file(xlsx) returns rows as TSV")
  out = await agent.read_file("memo.docx")
  check("stiff clay" in out, "read_file(docx) returns paragraph text")
  out = await agent.read_file("notes.txt")
  check(out == "plain text", "read_file(txt) unchanged")

  # 3. checklist: output dir and file from generic brief phrasing
  brief = (
      "You are working in `/filesystem/some_project__blind`. The project documents are under"
      " `/filesystem/some_project__blind/` (read `task.md` there first); write your deliverable to"
      " `/filesystem/some_project__blind/output/submission.zip`.\n\nWrite one file, `output/submission.zip`,"
      " containing at its root:\n\n### 1. `schedule.xlsx`\n\n* **Items**: `item_id`, `qty`, `unit`.\n\n### 2. `basis.md`\n\n"
      "## How the deliverable is judged\n"
  )
  cl = checklist.extract(brief, "/filesystem")
  paths = [d.path for d in cl.deliverables]
  check(paths == ["/filesystem/some_project__blind/output/submission.zip"], f"zip deliverable path parsed: {paths}")
  z = cl.deliverables[0]
  check(z.members == ["schedule.xlsx", "basis.md"], f"zip members parsed: {z.members}")
  check(z.sheets.get("schedule.xlsx::Items") == ["item_id", "qty", "unit"], f"sheet columns parsed: {z.sheets}")
  brief2 = "Draft the memo as a Word document and save it as /filesystem/Reply_Memo_2026-11-10.docx. Two files are attached: Records.xlsx and TEMPLATE.docx."
  cl2 = checklist.extract(brief2, "/app")
  check([d.path for d in cl2.deliverables] == ["/filesystem/Reply_Memo_2026-11-10.docx"], "absolute docx path with digits parsed")
  check("/app/Records.xlsx" in cl2.inputs, "attached workbook is an input")
  brief3 = "Save the files that make up your answer under `output/` in this workspace."
  cl3 = checklist.extract(brief3, "/app/files")
  check([d.path for d in cl3.deliverables] == ["/app/files/output/"], f"output folder deliverable parsed: {[d.path for d in cl3.deliverables]}")
  smoke = "Create a file named `hello.txt` in the current working directory (`/app`) whose entire content is the single line:\n\nHELLO\n"
  cl4 = checklist.extract(smoke, "/app")
  check([d.path for d in cl4.deliverables] == ["/app/hello.txt"], "kit smoke task deliverable parsed")

  # 4. retry schedule: listed waits, then the cap for ever; Retry-After wins
  check(engine.retry_wait(1) == float(engine.RETRY_WAITS[0]), "retry_wait(1) is the first scheduled wait")
  late = engine.retry_wait(len(engine.RETRY_WAITS) + 50)
  check(0.75 * engine.RETRY_CAP_SEC <= late <= 1.25 * engine.RETRY_CAP_SEC, f"retry_wait past the schedule stays near the cap ({late:.0f}s)")
  check(engine.retry_wait(3, retry_after=7) == 8.0, "Retry-After replaces the schedule (+1 s slack)")
  import openai  # pylint: disable=g-import-not-at-top
  try:
    import httpx2 as httpx  # pylint: disable=g-import-not-at-top  # openai 3.x vendors httpx as httpx2
  except ImportError:
    import httpx  # pylint: disable=g-import-not-at-top

  req = httpx.Request("POST", "http://x/v1/chat/completions")
  e429 = openai.APIStatusError("429", response=httpx.Response(429, request=req, headers={"Retry-After": "12"}), body=None)
  e401 = openai.APIStatusError("401", response=httpx.Response(401, request=req), body=None)
  e503 = openai.APIStatusError("503", response=httpx.Response(503, request=req), body=None)
  check(engine.retry_after_of(e429) == 12.0, "retry_after_of reads the header")
  check(engine.retry_after_of(e503) is None, "retry_after_of is None without the header")
  check(engine.retryable(e429) and engine.retryable(e503) and not engine.retryable(e401), "429/503 retryable, 401 not")
  check(engine.retryable(engine.StreamCut("cut")), "a cut stream is retryable")

  # 5. context budget: a big workspace still fits the inventory cap
  files = [(1000 * i, f"/app/project/folder{i % 7}/file_{i:03d}.pdf") for i in range(400)]
  summaries = [f"- `/app/project/folder{i % 7}/file_{i:03d}.pdf` [pdf]: " + "lorem ipsum " * 60 for i in range(40)]
  inv = triage.compose(files, ["/app"], summaries, "python 3.12\nmodules available: openpyxl", max_chars=12000)
  check(len(inv) <= 12000, f"compose() fits the cap ({len(inv)} chars)")
  check("more files" in inv and "more files not summarised" in inv, "compose() says what it cut and how to read more")
  check("Tooling in the task container" in inv and "openpyxl" in inv, "compose() keeps the tooling probe")
  inv_small = triage.compose(files[:5], ["/app"], summaries[:2], "python 3.12")
  check("more files" not in inv_small and "lorem" in inv_small, "compose() leaves a small workspace whole")
  brief, inventory, tokens = harness.fit_context("s" * 3000, "i" * 8000, "b" * 20000, "v" * 40000, "c" * 1000, budget_tokens=10000)
  check(tokens <= 10500 and len(brief) + len(inventory) < 60000, f"fit_context trims to the budget ({tokens} tokens)")
  check(inventory.endswith("]") and "cut to fit" in inventory, "fit_context cuts the inventory with a note")
  check(len(brief) >= 1500, "fit_context keeps at least the head of the brief")
  b2, v2, t2 = harness.fit_context("s", "i" * 2000, "b" * 4000, "v" * 8000, "c", budget_tokens=10000)
  check(b2 == "b" * 4000 and v2 == "v" * 8000 and t2 < 10000, "fit_context leaves a small context alone")

  # 6. placeholders: every supported format parses, is detected, holds the marker and no shape from the brief
  d = checklist.Deliverable(path="/app/out/x.xlsx", kind="xlsx", sheets={"Schedule": ["item", "qty"]})
  for name in ("report.md", "memo.docx", "book.xlsx", "calc.pdf", "pack.zip", "data.json", "notes.txt"):
    data = verify.placeholder_bytes("/app/out/" + name, "the model never answered (HTTP 429 until the deadline)")
    info = parsers.parse(name, data, detail=400)
    check(data and info.get("ok") and verify.is_placeholder(info), f"placeholder {name} parses and is detected")
    issues, oks = [], []
    verify._check_bytes("/app/out/" + name, data, d, issues, oks)  # pylint: disable=protected-access
    check(any(i.startswith("PLACEHOLDER: ") for i in issues) and not oks, f"verify flags the {name} placeholder as a gap")
  check(verify.placeholder_bytes("/app/out/model.ifc", "x") is None and verify.placeholder_bytes("/app/out/plan.dxf", "x") is None, "no placeholder for CAD/BIM formats")
  x = parsers.parse("book.xlsx", verify.placeholder_bytes("/app/out/book.xlsx", "x"), detail=400)
  check("Schedule" not in x["sheets"], "placeholder workbook carries no sheet from the checklist")
  real = make_xlsx()
  issues, oks = [], []
  verify._check_bytes("/app/out/loads.xlsx", real, checklist.Deliverable(path="/app/out/loads.xlsx", kind="xlsx"), issues, oks)  # pylint: disable=protected-access
  check(not issues and oks, "a real workbook is not mistaken for a placeholder")

  # 7. VERIFY_TEMPLATE: deliverables paired with template files, then compared with them
  import openpyxl  # pylint: disable=g-import-not-at-top
  import docx as docx_mod  # pylint: disable=g-import-not-at-top

  cl7 = checklist.extract(
      "Write `output/submission.zip` containing at its root:\n\n### 1. `lateral_schedule.xlsx`\n\n### 2. `plan.dxf`\n\n### 3. `basis.md`\n",
      "/app",
  )
  files7 = [
      "/app/templates/lateral_schedule_template.xlsx", "/app/templates/plan_template.dxf",
      "/app/project/schedule_2024.xlsx", "/app/templates/memo_template.docx", "/app/library/example_register.xlsx",
  ]
  n7 = checklist.match_templates(cl7, files7)
  z7 = cl7.deliverables[0]
  check(
      z7.templates.get("lateral_schedule.xlsx") == files7[0] and z7.templates.get("plan.dxf") == files7[1]
      and "basis.md" not in z7.templates and n7 == 2,
      f"match_templates pairs zip members with templates by stem: {z7.templates}",
  )
  cl7b = checklist.extract("Save the memo as `/app/output/Reply_Memo.docx`.", "/app")
  checklist.match_templates(cl7b, files7)
  check(cl7b.deliverables[0].templates.get("") == files7[3], "the only template of a format is paired with the deliverable")
  check("templates" not in cl7.to_json(), "to_json leaves the template pairing out of the model's checklist draft")

  def book(rows, title="Register"):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = title
    for r in rows:
      ws.append(r)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()

  tpl_path = "/app/templates/register_template.xlsx"
  tinfo = parsers.parse(tpl_path, book([["id", "requirement", "status"]] + [[f"R-{i:02d}", "", ""] for i in range(1, 9)]))
  check(tinfo["sheets"]["Register"]["first_col"][1:3] == ["R-01", "R-02"], "parse_xlsx records the first column (row keys)")
  d7 = checklist.Deliverable(path="/app/out/register.xlsx", kind="xlsx")
  one = book([["id", "requirement", "status"], ["X1", "done", "ok"]])
  issues, oks = [], []
  verify._check_bytes(d7.path, one, d7, issues, oks, templates={"": (tpl_path, tinfo)})  # pylint: disable=protected-access
  check(any("lists 8 rows by key" in i and "R-01" in i for i in issues), f"verify flags template row keys missing from the deliverable: {issues}")
  full = book([["id", "requirement", "status"]] + [[f"R-{i:02d}", "met", "ok"] for i in range(1, 9)])
  issues, oks = [], []
  verify._check_bytes(d7.path, full, d7, issues, oks, templates={"": (tpl_path, tinfo)})  # pylint: disable=protected-access
  check(not issues and any("matches template" in o for o in oks), f"a register with every template key passes: {issues}")
  wrong = book([["key", "text"], ["R-01", "x"], ["R-02", "y"]], title="Sheet1")
  issues, oks = [], []
  verify._check_bytes(d7.path, wrong, d7, issues, oks, templates={"": (tpl_path, tinfo)})  # pylint: disable=protected-access
  check(any("sheet `Register` of the template is missing" in i for i in issues), f"verify flags a template sheet that is missing: {issues}")
  issues, oks = [], []
  verify._check_bytes(d7.path, full, d7, issues, oks)  # pylint: disable=protected-access
  check(not issues and not any("template" in o for o in oks), "without a template nothing is compared (flag off)")

  def memo(headings, body):
    doc = docx_mod.Document()
    for level, h in headings:
      doc.add_heading(h, level)
    doc.add_paragraph(body)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()

  tdoc = parsers.parse("memo_template.docx", memo([(0, "Memo"), (1, "Determination"), (1, "Basis")], "[Project]"))
  dd = checklist.Deliverable(path="/app/out/memo.docx", kind="docx")
  issues, oks = [], []
  verify._check_bytes(dd.path, memo([], "The footing bears on stiff clay. " * 20), dd, issues, oks, templates={"": ("/app/templates/memo_template.docx", tdoc)})  # pylint: disable=protected-access
  check(any("section headings" in i and "Determination" in i for i in issues), f"verify flags template headings missing from a memo: {issues}")
  issues, oks = [], []
  verify._check_bytes(dd.path, memo([(0, "Memo"), (1, "Determination"), (1, "Basis")], "The footing bears on stiff clay. " * 20), dd, issues, oks, templates={"": ("/app/templates/memo_template.docx", tdoc)})  # pylint: disable=protected-access
  check(not issues, f"a memo with the template's headings passes: {issues}")

  # 8. READ_REPEAT_CHARS: a second read of the same file comes back short, with a pointer
  files8 = {"/app/long.txt": b"line of text\n" * 500}
  agent8 = engine.Agent(StubSession(files8), "sys", [])
  engine.READ_REPEAT_CHARS = 2000
  try:
    agent8.turn = 1
    first = await agent8.read_file("long.txt")
    agent8.turn = 2
    again = await agent8.read_file("long.txt")
    agent8.turn = 3
    other = await agent8.read_file("/app/long.txt")
  finally:
    engine.READ_REPEAT_CHARS = 0
  check(len(first) == 6500 and "already read" not in first, "first read_file returns the whole file")
  check(len(again) < 2600 and "already read long.txt in full at turn 1" in again, f"repeat read_file is cut with a note ({len(again)} chars)")
  check("already read" in other, "the repeat check resolves relative and absolute paths alike")
  agent8b = engine.Agent(StubSession(files8), "sys", [])
  agent8b.turn = 1
  await agent8b.read_file("long.txt")
  agent8b.turn = 2
  check(len(await agent8b.read_file("long.txt")) == 6500, "with READ_REPEAT_CHARS=0 (default) a repeat read is unchanged")

  # 9. TEMPERATURE: sent when set, dropped when the endpoint refuses it
  import os  # pylint: disable=g-import-not-at-top
  os.environ["TEMPERATURE"] = "0.2"
  try:
    a9 = engine.Agent(StubSession({}), "sys", [])
  finally:
    del os.environ["TEMPERATURE"]
  check(a9.sampling == {"temperature": 0.2}, f"TEMPERATURE=0.2 is sent as the sampling temperature: {a9.sampling}")
  check(a9.drop_sampling("Unknown parameter: 'temperature'") and not a9.sampling, "a 400 naming temperature drops it")
  check(not a9.drop_sampling("max_completion_tokens unsupported"), "an unrelated 400 leaves sampling alone")
  check(engine.Agent(StubSession({}), "sys", []).sampling == {}, "no TEMPERATURE: nothing extra is sent")

  # 10. COMPACT_KEEP_OPENING: notes-compaction keeps the brief/checklist/inventory message
  async def compacted(flag: bool) -> list[dict]:
    opening = [{"role": "user", "content": "INSTRUCTION"}, {"role": "user", "content": "CONTEXT with checklist"}]
    a = engine.Agent(StubSession({}), "sys", opening)
    a.messages = [{"role": "system", "content": "sys"}, *opening]
    for i in range(12):
      a.messages.append({"role": "assistant", "content": f"step {i}", "tool_calls": [{"id": f"c{i}", "type": "function", "function": {"name": "bash", "arguments": "{}"}}]})
      a.messages.append({"role": "tool", "tool_call_id": f"c{i}", "content": f"result {i}"})

    async def notes(*args, **kwargs):
      r = engine.Reply()
      r.text, r.finish = "NOTES SO FAR", "stop"
      return r

    a.stream = notes
    engine.COMPACT_KEEP_OPENING = flag
    try:
      done = await a.compact()
    finally:
      engine.COMPACT_KEEP_OPENING = False
    check(done, f"compact(flag={flag}) replaced turns with notes")
    return a.messages

  m_on = await compacted(True)
  check(m_on[2]["content"] == "CONTEXT with checklist" and m_on[3]["content"].startswith("Your notes"), "COMPACT_KEEP_OPENING=1 keeps the context message in front of the notes")
  m_off = await compacted(False)
  check(m_off[2]["content"].startswith("Your notes"), "default compaction keeps only the system prompt and instruction (unchanged behaviour)")

  # 10b. Claude: no piecemeal cuts of old tool results (each is a history edit); the notes replace the turns once,
  # and no thinking block is replayed after them
  async def claude_compacted(force: bool) -> tuple[engine.Agent, list[str]]:
    a = engine.Agent(StubSession({}), "sys", [{"role": "user", "content": "INSTRUCTION"}])
    a.messages = [{"role": "system", "content": "sys"}, {"role": "user", "content": "INSTRUCTION"}]
    for i in range(20):
      a.messages.append({"role": "assistant", "content": None, "thinking_blocks": [{"type": "thinking", "thinking": "", "signature": f"s{i}"}],
                         "tool_calls": [{"id": f"c{i}", "type": "function", "function": {"name": "bash", "arguments": "{}"}}]})
      a.messages.append({"role": "tool", "tool_call_id": f"c{i}", "content": "x" * 2000})
    sent: list[str] = []

    async def notes(messages, *args, **kwargs):
      sent.append(messages[3]["content"])
      r = engine.Reply()
      r.text, r.finish = "NOTES", "stop"
      return r

    a.stream = notes
    engine.CACHE_MARK = True
    try:
      await a.compact(force=force)
    finally:
      engine.CACHE_MARK = False
    return a, sent

  a10, sent10 = await claude_compacted(False)
  check(bool(sent10) and len(sent10[0]) == 2000, "Claude: the notes call sees the old tool results uncut (no piecemeal edit before it)")
  check(a10.messages[2]["content"].startswith("Your notes") and len(a10.messages) == 9, f"Claude: the older turns are replaced by notes once: {len(a10.messages)} messages")
  check(not any(m.get("thinking_blocks") for m in a10.messages), "Claude: no thinking block is replayed after the notes")
  a10f, _ = await claude_compacted(True)
  cut10 = [n for n, m in enumerate(a10f.messages) if m["role"] == "tool" and m["content"].endswith("...]")]
  check(bool(cut10) and not any(m.get("thinking_blocks") for m in a10f.messages[min(cut10):]), "Claude: a forced cut (context full) drops the thinking blocks after the first edited result")
  check(engine.object_schema(None) == {"type": "object", "properties": {}} and engine.object_schema({"$schema": "x", "properties": {"a": {"type": "string"}}}) == {"properties": {"a": {"type": "string"}}, "type": "object"},
        "an MCP tool schema without type object gets it (Claude refuses the whole request otherwise)")
  a10r = engine.Agent(StubSession({}), "sys", [])
  a10r.messages = [{"role": "assistant", "content": "t", "thinking_blocks": [{"type": "thinking", "thinking": "", "signature": "s"}]}]
  err10 = "messages.7.content.0: Invalid `signature` in `thinking` block. The block is bound to a different conversation."
  check(await a10r.remedy(err10) and not a10r.messages[0]["thinking_blocks"], "a refused thinking block: all blocks are dropped and the call repeated")
  check(not await a10r.remedy(err10), "the same refusal with no block left is not repeated")

  # 11. NOTES_PHASE: the notes path and the read-sweep nudge
  cl11 = checklist.extract("Save the files that make up your answer under `output/` in this workspace.", "/app/files")
  check(harness.notes_path_for(cl11) == "/app/files/harness_notes.md", f"notes live next to the brief: {harness.notes_path_for(cl11)}")
  cl11b = checklist.Checklist(workdir="/app", base="/app/output", deliverables=[checklist.Deliverable(path="/app/output/", kind="dir")])
  check(harness.notes_path_for(cl11b) == "/tmp/harness_notes.md", "notes never land inside a deliverable folder")
  hooks = harness.SiteHooks(StubSession({}), cl7, "/app/harness_notes.md")
  nudges = []
  for t in range(1, 7):
    hooks.on_tool("read_file", {"path": f"/app/doc{t}.pdf"}, "text")
    nudges.append(hooks.after_tools(t, None))
  check(not any(nudges[:5]) and "without updating `/app/harness_notes.md`" in nudges[5], f"six read-only turns trigger one notes nudge: {[bool(n) for n in nudges]}")
  hooks.on_tool("write_file", {"path": "harness_notes.md", "content": "# notes"}, "ok")
  check(hooks.after_tools(7, None) == "" and hooks.since_notes == 0, "writing the notes resets the sweep counter")
  hooks.on_tool("bash", {"command": "cat >> /app/harness_notes.md <<'EOF'\n- value\nEOF"}, "exit code 0")
  hooks.after_tools(8, None)
  check(hooks.since_notes == 0, "appending to the notes with bash counts as an update")
  quiet = harness.SiteHooks(StubSession({}), cl7)
  for t in range(1, 10):
    quiet.on_tool("read_file", {"path": "/app/x.pdf"}, "text")
    check_nudge = quiet.after_tools(t, None)
  check(check_nudge == "" and quiet.notes_nudges == 0, "without NOTES_PHASE there is no notes nudge")

  # 12. PROVENANCE_CHECK: designations in tabular deliverables looked up in the input corpus
  check(verify.designation_like("40/7") and verify.designation_like("BOLT-12") and verify.designation_like("KINDK") and verify.designation_like("Kind K") and verify.designation_like("W36x150") and verify.designation_like("ASD"), "code-like strings count as designations")
  check(not verify.designation_like("12.5") and not verify.designation_like("Z1") and not verify.designation_like("yes") and not verify.designation_like("steel plate") and not verify.designation_like("N/A") and not verify.designation_like("2026-07-31"), "numbers, row keys, words, dates and n/a do not")
  corpus = verify.Corpus()
  corpus.add("ACME P-40 catalogue: size 18, 20, 22; pattern 40/7 and 40/4; joint Kind K bolts BOLT-12 at 12 in.")
  check(corpus.has("40/7") and corpus.has("KINDK") and corpus.has("kind-k") and corpus.has("Bolt-12") and not corpus.has("KINDL") and not corpus.has("40/9"), "corpus lookup is case-, separator- and space-insensitive")
  zones = book(
      [["item_id", "size", "pattern", "joint", "fastener", "note"],
       ["Z1", 18, "40/7", "KINDK", "FIX-X9", "edge item"],
       ["Z2", 20, "40/9", "KINDK", "FIX-X9", "field"],
       ["Z3", 20, "40/7", "Kind K", "FIX-X9", "field"]],
      title="Items",
  )
  d12 = checklist.Deliverable(path="/app/out/parts_plan.xlsx", kind="xlsx")
  rep = verify.Report([], [])
  verify._check_bytes(d12.path, zones, d12, rep.issues, rep.ok, report=rep)  # pylint: disable=protected-access
  check(set(rep.tokens) == {"40/7", "40/9", "KINDK", "Kind K", "FIX-X9"} and rep.tokens["KINDK"]["n"] == 2, f"tokens come from data columns, not row keys or free text: {rep.tokens}")
  check(rep.infos and rep.infos[0][1]["kind"] == "xlsx", "verify keeps the parsed info for the substance report")
  flagged: set[str] = set()
  found = verify.provenance_issues(rep, corpus, flagged)
  check(len(found) == 3 and found[0].startswith("UNSOURCED: `FIX-X9`") and any("`40/9`" in f for f in found) and not any("KINDK" in f for f in found), f"unsourced designations are reported, most frequent first, sourced ones not: {found}")
  check(verify.provenance_issues(rep, corpus, flagged) == [], "a token is flagged once per run")
  rep.issues += found
  check("UNSOURCED" not in verify.summary_lines(rep), "provenance findings stay out of the final message")
  ids = book([["pier", "panel", "line"], ["S01-L12", "S01", "S"], ["S02-L12", "S02", "S"], ["S03-L12", "S03", "S"], ["S04-L12", "S04", "N"], ["S05-L12", "S05", "N"]], title="Piers")
  rep2 = verify.Report([], [])
  verify._check_bytes("/app/out/piers.xlsx", ids, checklist.Deliverable(path="/app/out/piers.xlsx", kind="xlsx"), rep2.issues, rep2.ok, report=rep2)  # pylint: disable=protected-access
  check(not rep2.tokens, f"identifier columns (unique per row) and simple ids are skipped: {rep2.tokens}")
  z = io.BytesIO()
  import zipfile as _zipfile  # pylint: disable=g-import-not-at-top
  with _zipfile.ZipFile(z, "w") as zf:
    zf.writestr("parts_plan.xlsx", zones)
    zf.writestr("basis.md", "# Basis\nshort\n")
  rep3 = verify.Report([], [])
  verify._check_bytes("/app/out/submission.zip", z.getvalue(), checklist.Deliverable(path="/app/out/submission.zip", kind="zip"), rep3.issues, rep3.ok, report=rep3)  # pylint: disable=protected-access
  check("KINDK" in rep3.tokens and "parts_plan.xlsx" in rep3.tokens["KINDK"]["where"], "zip members are scanned too")
  sub = verify.substance_lines(rep3)
  check("basis.md: 14 characters" in sub and "(thin)" in sub and "sheet `Items`: 3 data rows" in sub and sub.index("basis.md") < sub.index("Items"), f"substance report lists rows/chars, thinnest first: {sub}")

  # 13. FINISH_GATE + error-streak hint in the hooks
  import os as _os  # pylint: disable=g-import-not-at-top

  class GateSession(StubSession):
    def __init__(self, files, left):
      super().__init__(files)
      self.left = left
      self.logs = []

    def time_left(self):
      return self.left

    async def log(self, text):
      self.logs.append(text)

    async def read_result(self, path):
      data = self.files.get(path)
      if data is None:
        return {"ok": False}
      import base64  # pylint: disable=g-import-not-at-top
      return {"ok": True, "size": len(data), "content_b64": base64.b64encode(data).decode()}

  cl13 = checklist.Checklist(workdir="/app", base="/app", deliverables=[checklist.Deliverable(path="/app/out/parts_plan.xlsx", kind="xlsx")])
  harness.FINISH_GATE, harness.ENG_REVIEW, engine.MAX_TURNS = True, False, 100
  try:
    g = harness.SiteHooks(GateSession({"/app/out/parts_plan.xlsx": zones}, 3 * 3600), cl13)
    first = await g.on_final("done", 30)
    check(first is not None and "pass 1 of 2" in first and "sheet `Items`: 3 data rows" in first and "30 of 100 turns" in first, "a tool-free answer at turn 30/100 with 3 h left gets the second-pass prompt")
    check(await g.on_final("done", 31) is None, "no second pass without tool work since the first")
    g.on_tool("bash", {"command": "python3 x.py"}, "exit code 0\nok")
    second = await g.on_final("done", 40)
    check(second is not None and "pass 2 of 2" in second, "tool work since the last pass opens the next one")
    g.on_tool("bash", {"command": "python3 x.py"}, "exit code 0\nok")
    check(await g.on_final("done", 45) is None, "FINISH_GATE_PASSES bounds the passes")
    late = harness.SiteHooks(GateSession({"/app/out/parts_plan.xlsx": zones}, 3 * 3600), cl13)
    check(await late.on_final("done", 80) is None, "past three quarters of the turn budget the answer is accepted")
    mid = harness.SiteHooks(GateSession({"/app/out/parts_plan.xlsx": zones}, 3 * 3600), cl13)
    check(await mid.on_final("done", 60) is not None, "at 60 of 100 turns the gate is still open (review rounds end past half the budget)")
    short = harness.SiteHooks(GateSession({"/app/out/parts_plan.xlsx": zones}, 30 * 60), cl13)
    check(await short.on_final("done", 10) is None, "with under FINISH_GATE_MINUTES left the answer is accepted")
  finally:
    harness.FINISH_GATE, harness.ENG_REVIEW, engine.MAX_TURNS = False, True, int(_os.environ.get("MAX_TURNS", "160"))
  off = harness.SiteHooks(GateSession({"/app/out/parts_plan.xlsx": zones}, 3 * 3600), cl13)
  harness.ENG_REVIEW = False
  try:
    check(await off.on_final("done", 30) is None, "without FINISH_GATE the answer is accepted as before")
  finally:
    harness.ENG_REVIEW = True
  harness.IO_HELPERS = True
  try:
    h = harness.SiteHooks(StubSession({}), cl13)
    hints = []
    for t in range(1, 5):
      h.on_tool("bash", {"command": "python3 -c 'import ezdxf; ezdxf.read(\"x\")'"}, "exit code 1\nTraceback (most recent call last):\n  TypeError")
      hints.append(h.after_tools(t, None))
    check(not hints[0] and not hints[1] and "3 failing commands in a row" in hints[2] and "/tmp/ple_io.py" in hints[2] and not hints[3], f"three failing bash calls in a row trigger one hint: {[bool(x) for x in hints]}")
    h.on_tool("bash", {"command": "ls"}, "exit code 0\nfile")
    check(h.err_streak == 0, "a successful call resets the streak")
  finally:
    harness.IO_HELPERS = False
  h2 = harness.SiteHooks(StubSession({}), cl13)
  for t in range(1, 6):
    h2.on_tool("bash", {"command": "x"}, "exit code 1\nTraceback (most recent call last):")
    hint_off = h2.after_tools(t, None)
  check(hint_off == "", "without IO_HELPERS there is no streak hint")

  # 14. PROVENANCE_CHECK end to end in the hooks: corpus from the listing, UNSOURCED into the repair round
  harness.PROVENANCE_CHECK, harness.ENG_REVIEW = True, False
  try:
    gs = GateSession({"/app/out/parts_plan.xlsx": zones, "/app/project/catalogue.txt": b"ACME P-40: pattern 40/7, 40/4; joint Kind K; fastener FIX-X9"}, 3 * 3600)
    hp = harness.SiteHooks(gs, cl13, files=[(60, "/app/project/catalogue.txt"), (100, "/app/out/parts_plan.xlsx")])
    fb = await hp.on_final("done", 30)
    check(fb is not None and "opened your deliverables" in fb and "UNSOURCED: `40/9`" in fb and "FIX-X9" not in fb and "KINDK" not in fb, f"an unsourced designation starts a repair round; sourced ones pass: {fb}")
    check(hp.corpus is not None and hp.corpus.files == 1 and any("provenance: corpus of 1 input files" in l for l in gs.logs), f"the corpus is built from the inputs only (deliverables excluded): {gs.logs}")
    fb2 = await hp.on_final("done", 32)
    check(fb2 is None and any("every designation" in o for o in hp.last_report.ok), f"the same token is not flagged twice; the clean verdict goes into the ok lines: {fb2}")
  finally:
    harness.PROVENANCE_CHECK, harness.ENG_REVIEW = False, True

  # 15. Variant D: ple_io writers round-trip through the readers and the verifier's parsers
  import json as _json  # pylint: disable=g-import-not-at-top
  import tempfile  # pylint: disable=g-import-not-at-top
  import zipfile as _zf  # pylint: disable=g-import-not-at-top
  import ple_io  # pylint: disable=g-import-not-at-top

  with tempfile.TemporaryDirectory() as tmp:
    pth = lambda n: _os.path.join(tmp, n)  # pylint: disable=g-long-lambda
    ents = [
        {"type": "LWPOLYLINE", "layer": "L-AREAS", "points": [[0, 0], [40, 0], [40, 20], [0, 20]], "closed": True},
        {"type": "LINE", "layer": "L-GRID", "start": [0, 10], "end": [40, 10], "color": 3},
        {"type": "CIRCLE", "layer": "L-HOLES", "center": [5, 5], "radius": 1.5},
        {"type": "TEXT", "layer": "L-LABELS", "text": "A1", "insert": [2, 2], "height": 0.8},
        {"type": "MTEXT", "layer": "L-LABELS", "text": "note", "insert": [3, 3], "height": 0.5},
    ]
    w = ple_io.dxf_write(pth("plan.dxf"), ents, units=2)
    check(w == {"L-AREAS": 1, "L-GRID": 1, "L-HOLES": 1, "L-LABELS": 2}, f"dxf_write counts entities per layer: {w}")
    raw_dxf = open(pth("plan.dxf"), "rb").read()
    lf_dxf = raw_dxf.replace(b"\r\n", b"\n")
    crlf_dxf = lf_dxf.replace(b"\n", b"\r\n")  # what CAD (and ezdxf on Windows) writes; used to parse as an empty drawing
    pinfo = parsers.parse("plan.dxf", crlf_dxf, detail=400)
    pinfo_lf = parsers.parse("plan.dxf", lf_dxf, detail=400)
    check(pinfo_lf["by_layer"] == pinfo["by_layer"] and pinfo_lf["layers"] == pinfo["layers"] and pinfo["by_layer"], "CRLF and LF drawings parse the same")
    check(pinfo["ok"] and all(l in pinfo["layers"] for l in w) and pinfo["by_layer"] == w and pinfo["insunits"] == 2, f"the verifier's parser sees the layers in the table and on the entities: {pinfo.get('layers')} {pinfo.get('by_layer')}")
    back = ple_io.dxf_entities(pth("plan.dxf"), layer="L-AREAS")
    check(len(back) == 1 and back[0]["closed"] and back[0]["points"][2] == (40.0, 20.0), f"dxf_entities reads the polyline back with its coordinates: {back}")
    try:
      ple_io.dxf_write(pth("bad.dxf"), [{"type": "SPLINE", "layer": "X"}])
      check(False, "an unknown entity type raises")
    except ValueError as exc:
      check("SPLINE" in str(exc), "an unknown entity type raises with the type named")
    wx = ple_io.xlsx_write(pth("book.xlsx"), {"Params": [["key", "value"], ["K_FT", 12.5]], "Items": [["item_id", "span_ft", "load_psf"], ["I1", 30, 45.0]]})
    rows = ple_io.xlsx_rows(pth("book.xlsx"))
    check(wx == {"Params": 2, "Items": 2} and rows["Items"][1] == ["I1", 30, 45.0] and list(rows) == ["Params", "Items"], f"xlsx_write writes values the reader gets back: {rows}")
    names = ple_io.zip_write(pth("pack.zip"), [pth("plan.dxf"), pth("book.xlsx")])
    check(names == ["plan.dxf", "book.xlsx"] and _zf.ZipFile(pth("pack.zip")).namelist() == names, "zip_write puts the files at the root")
    with open(pth("spec.json"), "w", encoding="utf-8") as fh:
      _json.dump({"units": 4, "entities": ents[:2]}, fh)
    with open(pth("sheets.json"), "w", encoding="utf-8") as fh:
      _json.dump({"S": [["a", "b"], [1, 2]]}, fh)
    rc = ple_io.main(["write-dxf", pth("spec.json"), pth("cli.dxf")])
    rc2 = ple_io.main(["write-xlsx", pth("sheets.json"), pth("cli.xlsx")])
    rc3 = ple_io.main(["write-zip", pth("cli.zip"), pth("cli.dxf"), pth("cli.xlsx")])
    check(rc == 0 and rc2 == 0 and rc3 == 0 and parsers.parse("cli.dxf", open(pth("cli.dxf"), "rb").read(), detail=100)["insunits"] == 4 and _zf.ZipFile(pth("cli.zip")).namelist() == ["cli.dxf", "cli.xlsx"], "the write-dxf / write-xlsx / write-zip commands work from the CLI")
    with open(pth("g.txt"), "w", encoding="utf-8") as fh:
      fh.write("alpha\nbeta 12\n")
    check(ple_io.main(["grep", pth("g.txt"), "beta"]) == 0, "grep still takes one pattern after the CLI change")

    # DXF_LAYER_CHECK: layers judged by their entities, with the fix in the message
    d15 = checklist.Deliverable(path="/app/out/plan.dxf", kind="dxf", layers=["L-AREAS", "L-HOLES", "L-NOTES"])
    import ezdxf as _ezdxf  # pylint: disable=g-import-not-at-top
    doc = _ezdxf.new("R2010")
    doc.layers.add("L-NOTES")  # defined, nothing on it
    msp = doc.modelspace()
    msp.add_line((0, 0), (1, 1), dxfattribs={"layer": "L-AREAS"})  # used, not in the table
    doc.saveas(pth("ent.dxf"))
    ent_dxf = open(pth("ent.dxf"), "rb").read()
    verify.LAYER_ENTITIES = True
    try:
      issues, oks = [], []
      verify._check_bytes(d15.path, ent_dxf, d15, issues, oks)  # pylint: disable=protected-access
      check(any("no entities on required layer(s) ['L-HOLES', 'L-NOTES']" in i and "['L-NOTES'] exist in the layer table but hold nothing" in i and "['L-HOLES'] do not exist at all" in i and "doc.layers.add" in i for i in issues), f"the layer finding separates empty from absent layers and names the fix: {issues}")
      check(any("entities use layer(s) ['L-AREAS'] that are not in the layer table" in i for i in issues), f"entities on an undeclared layer are reported with the fix: {issues}")
      issues, oks = [], []
      verify._check_bytes(d15.path, open(pth("plan.dxf"), "rb").read(), checklist.Deliverable(path="/app/out/plan.dxf", kind="dxf", layers=["L-AREAS", "L-HOLES"]), issues, oks)  # pylint: disable=protected-access
      check(not issues and any("per layer {'L-AREAS': 1" in o for o in oks), f"a drawing with entities on every required layer passes and reports entities per layer: {issues} {oks}")
    finally:
      verify.LAYER_ENTITIES = False
    issues, oks = [], []
    verify._check_bytes(d15.path, ent_dxf, d15, issues, oks)  # pylint: disable=protected-access
    check(len(issues) == 1 and "DXF lacks layers ['L-AREAS', 'L-HOLES']" in issues[0], f"with the switch off the table-only check is unchanged: {issues}")

  # VALUE_CHECK: empty columns, text under unit headers or unit keys, duplicate keys; READBACK echo
  check(verify.unit_of("load_plf") == "plf" and verify.unit_of("Width (mm)") == "mm" and verify.unit_of("K_FT") == "ft" and verify.unit_of("qty") == "" and verify.unit_of("item_id") == "" and verify.unit_of("ft") == "", "unit_of reads the unit a header ends with, and nothing else")
  check(verify.as_number("1/2") == 0.5 and verify.as_number("1-1/4") == 1.25 and verify.as_number("2 1/2") == 2.5 and verify.as_number("1/0") is None and verify.as_number("36/7/4") is None, "as_number reads fractional trade sizes as numbers")
  check(verify.as_number("1,250.5") == 1250.5 and verify.as_number(" 12 ") == 12 and verify.as_number("12 x 8") is None and verify.as_number(True) is None and verify.as_number("") is None, "as_number parses numbers with separators and rejects text")
  wb15 = openpyxl.Workbook()
  ws = wb15.active
  ws.title = "Items"
  for r in [["item_id", "span_ft", "load_psf", "count", "note"], ["I1", 30, 45.0, None, "edge"], ["I2", "30 x 12", 50.0, None, ""], ["I1", 28, "see note", None, ""], ["I3", 26, 40.0, None, ""]]:
    ws.append(r)
  ws2 = wb15.create_sheet("Params")
  for r in [["key", "value"], ["K_FT", "12 x 8"], ["PRESSURE_PSF", "7.25"], ["FACTOR", "n/a"]]:
    ws2.append(r)
  buf15 = io.BytesIO()
  wb15.save(buf15)
  d15x = checklist.Deliverable(path="/app/out/book.xlsx", kind="xlsx")
  rep15 = verify.Report([], [])
  verify._check_bytes(d15x.path, buf15.getvalue(), d15x, rep15.issues, rep15.ok, report=rep15)  # pylint: disable=protected-access
  check([t[1] for t in rep15.tables] == ["Items", "Params"] and len(rep15.tables[0][2]) == 5, f"verify keeps the rows of every sheet for the value checks: {[(t[1], len(t[2])) for t in rep15.tables]}")
  vi = verify.value_issues(rep15)
  check(any("column(s) ['count'] have a header and no values in 4 rows" in i for i in vi), f"an empty column is reported: {vi}")
  check(any("column `span_ft` names a unit but holds text in 1 of 4 cells" in i and "30 x 12" in i for i in vi), f"text in a unit column is reported with examples: {vi}")
  check(any("column `load_psf`" in i for i in vi), f"text in a second unit column is reported: {vi}")
  check(any("row key(s) ['I1'] appear more than once" in i for i in vi), f"duplicate row keys are reported: {vi}")
  check(any("keys that name a unit hold text instead of one number" in i and "K_FT='12 x 8'" in i and "PRESSURE_PSF" not in i and "FACTOR" not in i for i in vi), f"a key/value sheet: text under a unit key is reported, numbers and unitless keys are not: {vi}")
  check(vi[-1].startswith("VALUES means") and all(i.startswith("VALUES") for i in vi), "every finding carries the VALUES prefix and the explanation comes last")
  clean = book([["item_id", "span_ft", "load_psf"], ["I1", 30, 45.0], ["I2", 28, "50"], ["I3", 26, 40.0]], title="Items")
  repc = verify.Report([], [])
  verify._check_bytes(d15x.path, clean, d15x, repc.issues, repc.ok, report=repc)  # pylint: disable=protected-access
  check(verify.value_issues(repc) == [], "a clean table has no VALUES finding (numbers stored as text count as numbers)")
  # false findings seen in real runs: unit strings read as designations, repeats under a non-key first column, long-format tables
  check(all(verify.unit_expression(u) and not verify.designation_like(u) for u in ("USD/sf", "in^2", "kips/ft", "kN/m2")), "unit strings are not designations")
  check(all(verify.designation_like(d) and not verify.unit_expression(d) for d in ("36/7", "W12x26", "A/B", "20GA")), "designations are not taken for units")
  check(verify._squash("PL8×5/8") == verify._squash("PL8x5/8"), "a multiplication sign squashes like x")  # pylint: disable=protected-access
  def _vi(rows):
    rep = verify.Report([], [])
    verify._check_bytes(d15x.path, book(rows, title="T"), d15x, rep.issues, rep.ok, report=rep)  # pylint: disable=protected-access
    return verify.value_issues(rep)
  check(_vi([["document", "pages"], ["RPT-2031-04", 3], ["RPT-2031-04", 5], ["LTR-019", 1], ["SCH-A7", 2]]) == [], "repeats under a first column that names no key are not duplicate keys")
  long_rows = [["wall_id", "case", "shear_kN"]] + [[w, c, 10.0] for w in ("W1", "W2", "W3") for c in ("C1", "C2", "C3", "C4")]
  check(_vi(long_rows) == [], "a long-format table (one row per key x case) has no duplicate-key finding")
  check(any("row key(s) ['W1']" in i for i in _vi([["wall_id", "shear_kN", "len_m"], ["W1", 1.0, 5.0], ["W1", 2.0, 6.0], ["W2", 3.0, 7.0], ["W3", 4.0, 8.0]])), "a repeated key under a key-named column is still reported")
  rb = verify.readback_lines(rep15)
  check("sheet `Params`: K_FT=12 x 8, PRESSURE_PSF=7.25, FACTOR=n/a" in rb and "sheet `Items`: span_ft 26..30 (3); load_psf 40..50 (3)" in rb, f"readback echoes key/value sheets in full and min..max of unit columns: {rb}")
  rep15.issues += vi
  check("VALUES" not in verify.summary_lines(rep15), "value findings stay out of the final message")

  # the hooks: VALUE_CHECK opens a repair round once per finding; READBACK precedes the review prompt; IO_WRITERS extends the helper rules
  cl15 = checklist.Checklist(workdir="/app", base="/app", deliverables=[checklist.Deliverable(path="/app/out/book.xlsx", kind="xlsx")])
  harness.VALUE_CHECK, harness.READBACK, harness.ENG_REVIEW = True, True, True
  try:
    hv = harness.SiteHooks(GateSession({"/app/out/book.xlsx": buf15.getvalue()}, 3 * 3600), cl15)
    fb = await hv.on_final("done", 30)
    check(fb is not None and "opened your deliverables" in fb and "VALUES: " in fb and "['count']" in fb, f"VALUES findings start a repair round: {fb}")
    fb2 = await hv.on_final("done", 32)
    check(fb2 is not None and "VALUES: " not in fb2 and "engineering review pass" in fb2 and "What the harness read back" in fb2 and "K_FT=12 x 8" in fb2 and fb2.index("read back") < fb2.index("engineering review pass"), f"the same findings are not repeated; the review prompt carries the readback first: {fb2}")
    harness.READBACK = False
    hr = harness.SiteHooks(GateSession({"/app/out/book.xlsx": clean}, 3 * 3600), cl15)
    fb3 = await hr.on_final("done", 30)
    check(fb3 is not None and "read back" not in fb3 and "engineering review pass" in fb3, f"without READBACK the review prompt is unchanged: {fb3}")
  finally:
    harness.VALUE_CHECK, harness.READBACK, harness.ENG_REVIEW = False, False, True
  rules_off = harness.helper_rules()
  harness.IO_WRITERS = True
  try:
    rules_on = harness.helper_rules()
  finally:
    harness.IO_WRITERS = False
  check("write-dxf" not in rules_off and rules_on.startswith(rules_off) and "write-dxf SPEC.json OUT.dxf" in rules_on and "ple_io.dxf_write" in rules_on and "/tmp/ple_io.py" in rules_on, "IO_WRITERS appends the writer commands to the helper rules")

  # ---- variant E (DESIGN.md section 14): header rows named without a sheet, archive salvage, stalls, turn extensions
  import json as _json  # pylint: disable=g-import-not-at-top
  import subprocess as _sp  # pylint: disable=g-import-not-at-top
  import tempfile as _tf  # pylint: disable=g-import-not-at-top
  import zipfile as _zf  # pylint: disable=g-import-not-at-top

  def _book(sheets):
    import openpyxl  # pylint: disable=g-import-not-at-top
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for title, rows in sheets.items():
      ws = wb.create_sheet(title)
      for r in rows:
        ws.append(r)
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()

  brief16 = (
      "Write `output/package.zip` with the files below.\n\n### 1. `items.csv`\n\nOne row per item. Columns, exactly\n"
      "these names:\n\n```\nitem, length_m, size, note\n```\n\n### 2. `log.xlsx`\n\nOne requirement per row, in a sheet whose header\n"
      "row carries exactly these columns:\n\n```\nreq_id, document, clause, value\n```\n"
  )
  cl16 = checklist.extract(brief16, "/app")
  z16 = cl16.deliverables[0]
  check(z16.sheets.get("items.csv::*") == ["item", "length_m", "size", "note"] and z16.sheets.get("log.xlsx::*") == ["req_id", "document", "clause", "value"], f"a fenced column list after a wrapped 'columns ...:' phrase is read for csv and xlsx members: {z16.sheets}")

  def _issues16(csv_text, book):
    buf = io.BytesIO()
    with _zf.ZipFile(buf, "w") as zf:
      zf.writestr("items.csv", csv_text)
      zf.writestr("log.xlsx", book)
    rep = verify.Report([], [])
    verify._check_bytes(z16.path, buf.getvalue(), z16, rep.issues, rep.ok, report=rep)  # pylint: disable=protected-access
    return rep.issues
  good_csv = "item,length_m,size,note\nA1,2.5,M12,ok\n"
  good_book = _book({"Log": [["req_id", "document", "clause", "value"], ["R-1", "Spec 01", "2.1", 3]]})
  check(_issues16(good_csv, good_book) == [], f"a header on any sheet satisfies a header named without a sheet: {_issues16(good_csv, good_book)}")
  bare = _issues16(good_csv, _book({"Log": [["R-1", "Spec 01", "2.1", 3], ["R-2", "Spec 01", "2.2", 4]]}))
  check(len(bare) == 1 and "no sheet has the header row" in bare[0] and "sheet `*`" not in bare[0], f"a workbook without the header row is reported as that, not as a missing sheet named *: {bare}")
  part = _issues16(good_csv, _book({"Log": [["req_id", "document", "value"], ["R-1", "Spec 01", 3]]}))
  check(len(part) == 1 and "header lacks columns ['clause']" in part[0], f"a partly matching header names the missing columns: {part}")
  ren = _issues16("item,length,size,note\nA1,2.5,M12,ok\n", good_book)
  check(len(ren) == 1 and "items.csv" in ren[0] and "['length_m']" in ren[0], f"a renamed CSV column is reported: {ren}")

  # the salvage script, run for real in a temp folder: members in the output folder and in a mistyped sibling folder
  with _tf.TemporaryDirectory() as tmp:
    out, wrong = pathlib.Path(tmp) / "work" / "output", pathlib.Path(tmp) / "work_typo" / "output"
    out.mkdir(parents=True)
    wrong.mkdir(parents=True)
    (out / "items.csv").write_text(good_csv)
    (wrong / "log.xlsx").write_bytes(good_book)
    (wrong / "items.csv").write_text("old")
    _os.utime(wrong / "items.csv", (1, 1))
    target = str(out / "package.zip")

    def _run(members, roots):
      res = _sp.run(["bash", "-c", verify.assemble_command(target, members, roots)], capture_output=True, text=True, check=False)
      return _json.loads(res.stdout.strip().splitlines()[-1])
    got = _run(["items.csv", "log.xlsx", "basis.md"], [str(out), tmp])
    names = _zf.ZipFile(target).namelist()
    check(sorted(names) == ["items.csv", "log.xlsx"] and got["missing"] == ["basis.md"] and got["packed"]["items.csv"] == str(out / "items.csv") and _zf.ZipFile(target).read("items.csv").decode() == good_csv, f"the archive is packed from members found by name, the copy next to the archive first: {got}")
    again = _run(["items.csv", "log.xlsx"], [str(out), tmp])
    check(again["skipped"] and not again["packed"], f"a real archive at the path is never rebuilt: {again}")
    pathlib.Path(target).write_bytes(verify.placeholder_bytes(target, "test"))
    over = _run(["items.csv", "log.xlsx"], [str(out), tmp])
    check(sorted(over["packed"]) == ["items.csv", "log.xlsx"] and "PLACEHOLDER_README.txt" not in _zf.ZipFile(target).namelist(), "a placeholder archive is replaced by the packed one")
    pathlib.Path(target).unlink()
    loose = _run([], [str(out)])
    check(list(loose["packed"]) == ["items.csv"], f"without a member list the files next to the archive are packed: {loose}")
    pathlib.Path(target).unlink()
    (out / "items.csv").unlink()
    none = _run(["basis.md"], [str(out)])
    check(not none["packed"] and not pathlib.Path(target).exists(), "nothing on disk: no archive is written")

    # the hooks around it: the session runs commands in the temp folder
    class ExecSession(GateSession):
      async def exec(self, command, timeout_sec=120):
        res = _sp.run(["bash", "-c", command], capture_output=True, text=True, check=False)
        return {"ok": True, "exit_code": res.returncode, "output": res.stdout + res.stderr}

      async def read_result(self, path):
        p = pathlib.Path(path)
        if not p.is_file():
          return {"ok": False}
        import base64  # pylint: disable=g-import-not-at-top
        data = p.read_bytes()
        return {"ok": True, "size": len(data), "content_b64": base64.b64encode(data).decode()}

    (out / "items.csv").write_text(good_csv)
    cl17 = checklist.Checklist(workdir=tmp, base=tmp, deliverables=[checklist.Deliverable(path=target, kind="zip", members=["items.csv", "log.xlsx"])])
    harness.ARCHIVE_SALVAGE, harness.TURN_EXTEND_ROUNDS, harness.TURN_EXTEND_TURNS = True, 2, 40
    try:
      hs = harness.SiteHooks(ExecSession({}, 5 * 3600), cl17)
      hs.graced = True  # the grace turns are spent: the old loop ended here with a placeholder
      extra, msg = await hs.on_budget(172)
      check(extra == 40 and msg is not None and "extension 1 of 2" in msg and "packed by the harness" in msg and pathlib.Path(target).is_file(), f"at the turn budget the missing archive is packed and more turns are granted: {extra} {msg}")
      extra2, msg2 = await hs.on_budget(212)
      extra3, _ = await hs.on_budget(252)
      check(extra2 == 40 and "extension 2 of 2" in (msg2 or "") and extra3 == 0, "TURN_EXTEND_ROUNDS bounds the extensions")
      final = harness.compose_final("Let me pack it:", hs.last_report, "", hs.assembled)
      check("Harness note: package.zip was packed by the harness" in final, f"the final message says the harness packed the archive: {final}")
      low = harness.SiteHooks(ExecSession({}, 5 * 3600), cl17)
      low.graced, low.total_time = True, 20 * 3600
      (wrong / "log.xlsx").unlink()
      pathlib.Path(target).unlink()
      extra4, msg4 = await low.on_budget(160)
      check(extra4 == 40 and "lacks required member `log.xlsx`" in (msg4 or ""), f"open findings alone open an extension: {msg4}")
    finally:
      harness.ARCHIVE_SALVAGE, harness.TURN_EXTEND_ROUNDS = False, 0
    quiet = harness.SiteHooks(ExecSession({}, 5 * 3600), cl17)
    quiet.graced = True
    check(await quiet.on_budget(172) == (0, None), "with the switches off the turn budget ends the run as before")

  # complete files, most of the time unused: one extension; most of the time used: none
  cl18 = checklist.Checklist(workdir="/app", base="/app", deliverables=[checklist.Deliverable(path="/app/out/book.xlsx", kind="xlsx")])
  harness.TURN_EXTEND_ROUNDS = 1
  try:
    early = harness.SiteHooks(GateSession({"/app/out/book.xlsx": good_book}, 5 * 3600), cl18)
    early.session.left = 4 * 3600
    e_extra, e_msg = await early.on_budget(160)
    check(e_extra == harness.TURN_EXTEND_TURNS and "no problem in the files' shape" in (e_msg or ""), f"80% of the time left and clean files: extension granted: {e_msg}")
    late18 = harness.SiteHooks(GateSession({"/app/out/book.xlsx": good_book}, 5 * 3600), cl18)
    late18.session.left = 1 * 3600
    check(await late18.on_budget(160) == (0, None), "20% of the time left and clean files: no extension")
  finally:
    harness.TURN_EXTEND_ROUNDS = 0

  # STALL_NUDGE: an announced step is sent back; a summary is not; nudges for missing files last while the model works
  check(harness.announces_step("The totals are zero. Let me fix that:") == "Let me fix that:" and harness.announces_step("Now let me read the catalogue to see the options.") != "", "announces_step() sees a closing 'let me ...' sentence")
  check(harness.announces_step("## Deliverables\n\n- a.xlsx\n\n## Key results\n\n- 12 kN\n\n## Basis\n\nLet me know if anything is unclear.") == "" and harness.announces_step("All files are written and checked.") == "", "announces_step() leaves a summary alone")
  harness.STALL_NUDGE, harness.ENG_REVIEW = True, False
  try:
    st = harness.SiteHooks(GateSession({}, 3 * 3600), cl18)
    fb = [await st.on_final("Now let me read the catalogue:", t) for t in (5, 6, 7)]
    check(all(f and "called no tool" in f for f in fb) and st.continues == 0, "three announced steps in a row are sent back without using a continue nudge")
    fourth = await st.on_final("Now let me read the catalogue:", 8)
    check(fourth is not None and "do not exist yet" in fourth, "after STALL_MAX the reply goes through the normal checks")
    for turn in range(9, 9 + 3 * harness.MAX_CONTINUES):
      st.on_tool("bash", {"command": "ls"}, "exit code 0")
      nudge = await st.on_final("The inputs are read. Writing takes longer than planned.", turn)
    check(nudge is not None and "do not exist yet" in nudge, "missing-deliverable nudges do not run out while tool calls happen between them")
    idle = [await st.on_final("Still thinking about it.", 40 + i) for i in range(harness.MAX_CONTINUES + 3)]
    check(idle[-1] is None or "do not exist yet" not in idle[-1], "without tool calls between them the nudges still end")
  finally:
    harness.STALL_NUDGE, harness.ENG_REVIEW = False, True
  rep18 = verify.Report([], ["/app/out/book.xlsx: workbook, sheets Log (2 rows)"])
  once = harness.compose_final("Summary text.", rep18)
  twice = harness.compose_final(once, rep18)
  check(twice == once and twice.count("Files delivered") == 1, "compose_final() keeps one harness block when it is applied twice")

  # IFC: a project without a resolvable length unit is reported (a unit gate rejects such a file outright)
  import ifcopenshell as _ifc  # pylint: disable=g-import-not-at-top

  def _ifc_bytes(with_unit):
    f = _ifc.file(schema="IFC4")
    units = f.createIfcUnitAssignment([f.createIfcSIUnit(None, "LENGTHUNIT", "MILLI", "METRE")]) if with_unit else None
    proj = f.createIfcProject(_ifc.guid.new(), None, "P", None, None, None, None, None, units)
    site = f.createIfcSite(_ifc.guid.new(), None, "S")
    f.createIfcRelAggregates(_ifc.guid.new(), None, None, None, proj, [site])
    return f.to_string().encode()
  dm = checklist.Deliverable(path="/app/out/model.ifc", kind="ifc")
  r_no, r_yes = verify.Report([], []), verify.Report([], [])
  verify._check_bytes(dm.path, _ifc_bytes(False), dm, r_no.issues, r_no.ok, report=r_no)  # pylint: disable=protected-access
  verify._check_bytes(dm.path, _ifc_bytes(True), dm, r_yes.issues, r_yes.ok, report=r_yes)  # pylint: disable=protected-access
  check(any("no length unit" in i for i in r_no.issues) and not any("no length unit" in i for i in r_yes.issues), f"an IFC project without a length unit is reported, one with it is not: {r_no.issues} / {r_yes.issues}")

  # a brief file already in the workspace is never a deliverable
  cl19 = checklist.Checklist(workdir="/app", base="/app", deliverables=[checklist.Deliverable(path="/app/Task.md", kind="md"), checklist.Deliverable(path="/app/out/README.md", kind="md"), checklist.Deliverable(path="/app/out/model.ifc", kind="ifc")])
  n19 = harness.drop_brief_files(cl19, ["/app/Task.md", "/app/in/a.pdf"])
  check(n19 == 1 and [d.path for d in cl19.deliverables] == ["/app/out/README.md", "/app/out/model.ifc"], "a brief file already in the workspace is dropped from the checklist; a README the task asks for is kept")

  # 20. the dollar stops: TASK_BUDGET_USD in the engine (per task), scripts/opus_budget_guard.py at the proxy (per run)
  import importlib.util  # pylint: disable=g-import-not-at-top
  import json  # pylint: disable=g-import-not-at-top
  import os  # pylint: disable=g-import-not-at-top
  import tempfile  # pylint: disable=g-import-not-at-top
  import types  # pylint: disable=g-import-not-at-top

  def usage20(prompt, out, read=0, write=None):
    u = types.SimpleNamespace(prompt_tokens=prompt, completion_tokens=out, prompt_tokens_details=types.SimpleNamespace(cached_tokens=read))
    if write is not None:
      u.cache_creation_input_tokens = write
    return u

  c20 = engine.call_cost(usage20(300_000, 2_000, read=290_000, write=8_000), cache_marked=True)
  check(abs(c20 - (2_000 * 4 + 290_000 * 0.2 + 8_000 * 5 + 2_000 * 20) / 1e6) < 1e-9, f"call cost: input, cache read, cache write and output each at their own price: ${c20:.4f}")
  check(abs(engine.call_cost(usage20(100_000, 0, read=90_000), cache_marked=True) - (90_000 * 0.2 + 10_000 * 5) / 1e6) < 1e-9,
        "call cost: with cache marks and no write count, the uncached input is priced as a cache write (errs high)")
  check(abs(engine.call_cost(usage20(100_000, 30_000), cache_marked=False) - 1.0) < 1e-9 and engine.call_cost(None) == 0.0, "call cost: no cache marks, no usage")

  class PaidSession(StubSession):
    def __init__(self):
      super().__init__({})
      self.reported, self.logs = 0, []

    async def usage(self, *args):
      self.reported += 1

    async def log(self, text):
      self.logs.append(text)

  async def budget_run(budget: float) -> tuple[engine.Agent, PaidSession, str]:
    sess = PaidSession()
    sess.final_message = "FALLBACK"
    a = engine.Agent(sess, "sys", [{"role": "user", "content": "INSTRUCTION"}], max_turns=5)

    async def paid(messages, *args, **kwargs):
      r = engine.Reply()
      r.finish, r.usage = "tool_calls", usage20(100_000, 30_000)  # $1.00 a call without cache marks
      r.calls[0] = {"id": f"c{a.turn}", "name": "mcp_find", "arguments": '{"query": "x"}', "extra": {}, "function_extra": {}}
      return r

    async def no_finish(why):
      return "FINISHED"

    a.stream, a.finish = paid, no_finish
    engine.TASK_BUDGET_USD = budget
    try:
      text = await a.run()
    finally:
      engine.TASK_BUDGET_USD = 0.0
    return a, sess, text

  a20, s20, t20 = await budget_run(2.5)
  check(a20.turn == 3 and s20.reported == 3 and abs(engine.spent(s20) - 3.0) < 1e-9, f"task budget $2.50 at $1.00 a call: stopped after {a20.turn} calls, ${engine.spent(s20):.2f} spent")
  check(t20 == "FALLBACK" and "cost budget" in a20.failure and any("model loop stopped" in l for l in s20.logs), "task budget: the loop ends without a summary call, with the reason in Agent.failure and the log")
  a20b, s20b, t20b = await budget_run(0)
  check(a20b.turn == 5 and t20b == "FINISHED" and not a20b.failure and engine.spent(s20b) == 0.0, "no task budget (the default): the loop runs to its turn limit as before, nothing is tallied")
  s20c = PaidSession()
  s20c.spent_usd = 9.0
  engine.TASK_BUDGET_USD = 5.0
  try:
    check(await engine.one_shot(s20c, "sys", "user") == "", "task budget: a one_shot after the stop makes no call")
  finally:
    engine.TASK_BUDGET_USD = 0.0

  spec20 = importlib.util.spec_from_file_location("opus_budget_guard", str(pathlib.Path(__file__).resolve().parent.parent / "scripts" / "opus_budget_guard.py"))
  guard = importlib.util.module_from_spec(spec20)
  spec20.loader.exec_module(guard)
  chat20 = {"prompt_tokens": 300_000, "completion_tokens": 2_000, "prompt_tokens_details": {"cached_tokens": 290_000}, "cache_creation_input_tokens": 8_000}
  check(abs(guard.cost(chat20, "claude-opus-5-5") - c20) < 1e-9, "guard: the same call costs the same in the guard's ledger as in the engine")
  anth20 = {"input_tokens": 2_000, "output_tokens": 2_000, "cache_read_input_tokens": 290_000, "cache_creation_input_tokens": 8_000}
  check(abs(guard.cost(anth20, "vertex_ai/claude-opus-5-5") - c20) < 1e-9, "guard: Anthropic Messages usage (input_tokens without the cache) gives the same dollars")
  check(guard.cost(usage20(1_000_000, 0), "gemini-3.1-pro-preview") == 1.0, "guard: usage objects are read like dicts; other models get the ceiling price")
  with tempfile.TemporaryDirectory() as d20:
    led = os.path.join(d20, "ledger.jsonl")
    tally = guard.Tally(led)
    check(tally.read() == 0.0 and guard.total(led) == (0.0, 0), "guard: a ledger that does not exist yet is $0")
    for _ in range(3):
      guard.append(led, guard.entry("claude-opus-5-5", chat20))
    with open(led, "ab") as fh:
      fh.write(b'{"usd": 99')  # a line still being written
    check(abs(tally.read() - 3 * c20) < 1e-5 and tally.calls == 3 and abs(guard.total(led)[0] - 3 * c20) < 1e-5, f"guard: the ledger adds up, a torn line is not counted: ${tally.usd:.4f}")
    line20 = json.loads(open(led, encoding="utf-8").readline())
    check(set(line20) == {"t", "model", "input", "cache_read", "cache_write", "output", "usd"}, "guard: a ledger line holds tokens and dollars, no message content")
    check(guard.refused("claude-opus-5-5", 0.19, 0.2) == "" and "budget guard" in guard.refused("claude-opus-5-5", 0.2, 0.2) and guard.refused("claude-opus-5-5", 5.0, 0) == "",
          "guard: calls are refused from the budget on, never without a budget")
    check(guard.refused("gemini-3.1-pro-preview", 5.0, 1.0, "claude") == "" and guard.refused("claude-opus-5-5", 5.0, 1.0, "claude") != "", "guard: BUDGET_MODELS limits the refusal to the named models")
    os.remove(led)
    check(tally.read() == 0.0 and tally.calls == 0, "guard: a removed ledger starts the count again")
    for _ in range(3):
      guard.append(led, guard.entry("claude-opus-5-5", chat20))
    stop20 = os.path.join(d20, "STOP")
    check(guard.main(["watch", "--ledger", led, "--max-usd", "0.2", "--stop-file", stop20, "--interval", "0.01"]) == 3 and os.path.exists(stop20), "guard: watch exits 3 and leaves the stop file once the ledger passes the budget")
    check(guard.main(["status", "--ledger", led, "--max-usd", "100"]) == 0 and guard.main(["status", "--ledger", led, "--max-usd", "0.2"]) == 3, "guard: status reports under and over")
    a20r = engine.Agent(StubSession({}), "sys", [])
    check(not await a20r.remedy("Error code: 400 - {'error': '" + guard.refused("claude-opus-5-5", 5.0, 1.0) + "'}"), "guard: the engine has no remedy for the guard's refusal, so the loop ends instead of repeating the call")

  # 21. Opus cost and refusal guards: timeouts, failed notes, tool_choice, thinking after a refusal, MCP schemas
  httpx = engine.httpx
  import openai  # pylint: disable=g-import-not-at-top

  s21 = engine.object_schema({"anyOf": [{"type": "object", "properties": {"a": {"type": "string"}}, "required": ["a"]}, {"type": "object", "properties": {"b": {"type": "integer"}}}], "oneOf": [1], "allOf": "x", "description": "d"})
  check(not any(k in s21 for k in ("anyOf", "oneOf", "allOf")) and s21["type"] == "object" and set(s21["properties"]) == {"a", "b"} and "required" not in s21 and s21["description"] == "d",
        f"an MCP schema with anyOf/oneOf/allOf at the top loses them and offers the variants' parameters: {s21}")
  check(engine.object_schema({"type": "object", "properties": {"p": {"anyOf": [{"type": "string"}, {"type": "null"}]}}, "required": ["p"]}) == {"type": "object", "properties": {"p": {"anyOf": [{"type": "string"}, {"type": "null"}]}}, "required": ["p"]},
        "a combinator inside a parameter is left alone")

  def thinking_turn(i):
    return {"role": "assistant", "content": None, "thinking_blocks": [{"type": "thinking", "thinking": "", "signature": f"s{i}"}],
            "tool_calls": [{"id": f"c{i}", "type": "function", "function": {"name": "bash", "arguments": "{}"}}]}

  async def claude_run(script, max_turns=6, budget=None):
    """Runs the loop on Claude's path with `script(agent, messages, tool_choice)` as the model."""
    sess = PaidSession()
    sess.final_message = "FALLBACK"
    a = engine.Agent(sess, "sys", [{"role": "user", "content": "INSTRUCTION"}], max_turns=max_turns)
    seen = []

    async def model(messages, tool_choice, *args, **kwargs):
      seen.append((tool_choice, messages[-1].get("content") if isinstance(messages[-1].get("content"), str) else ""))
      return await script(a, messages, tool_choice)

    a.stream = model
    old_mark, old_waits, old_budget, old_cap = engine.CACHE_MARK, engine.RETRY_WAITS, engine.RETRY_BUDGET_SEC, engine.RETRY_CAP_SEC
    engine.CACHE_MARK, engine.RETRY_WAITS, engine.RETRY_CAP_SEC = True, (0,) * 8, 0
    if budget is not None:
      engine.RETRY_BUDGET_SEC = budget
    try:
      text = await a.run()
    finally:
      engine.CACHE_MARK, engine.RETRY_WAITS, engine.RETRY_BUDGET_SEC, engine.RETRY_CAP_SEC = old_mark, old_waits, old_budget, old_cap
    return a, sess, text, seen

  def tool_reply(a, thinking=True):
    r = engine.Reply()
    r.finish = "tool_calls"
    r.calls[0] = {"id": f"c{a.turn}", "name": "mcp_find", "arguments": '{"query": "x"}', "extra": {}, "function_extra": {}}
    if thinking:
      r.extra = {"thinking_blocks": [{"type": "thinking", "thinking": "", "signature": f"s{a.turn}"}]}
    return r

  # 21a. the wrap-up call keeps tool_choice auto for Claude, and a tool call in it is ignored
  async def to_the_end(a, messages, tool_choice):
    r = tool_reply(a)
    if "Stop working now" in (messages[-1].get("content") or "") or engine.NO_TOOLS in (messages[-1].get("content") or ""):
      r.text = "SUMMARY"
    return r

  a21, _, t21, seen21 = await claude_run(to_the_end, max_turns=3)
  check(t21 == "SUMMARY" and seen21[-1][0] == "auto" and seen21[-1][1].endswith(engine.NO_TOOLS) and a21.messages[-1]["role"] == "user",
        f"Claude's wrap-up call keeps tool_choice auto, is told not to call a tool, and its tool call is not run: {seen21[-1][0]}")
  check(all(c == "auto" for c, _ in seen21), "Claude: tool_choice never changes within a task (the cached conversation is read on every call)")

  # 21b. the notes call: tool_choice auto for Claude, and a failed one is not repeated on every turn
  async def notes_run(notes_text, turns=8):
    calls = {"notes": 0}

    async def script(a, messages, tool_choice):
      if messages[-1].get("content", "").startswith(engine.SUMMARY_PROMPT):
        calls["notes"] += 1
        calls["choice"], calls["tail"] = tool_choice, messages[-1]["content"]
        r = engine.Reply()
        r.text, r.finish = notes_text, "stop"
        r.calls[0] = {"id": "n", "name": "bash", "arguments": "{}", "extra": {}, "function_extra": {}}
        return r
      r = tool_reply(a)
      if "Stop working now" in (messages[-1].get("content") or ""):
        r.text = "SUMMARY"
      r.usage = usage20(400_000 + 1_000 * a.turn, 100, read=390_000)  # past COMPACT_AT_TOKENS on every turn
      return r

    sess = PaidSession()
    a = engine.Agent(sess, "sys", [{"role": "user", "content": "INSTRUCTION"}], max_turns=turns)

    async def model(messages, tool_choice, *args, **kwargs):
      return await script(a, messages, tool_choice)

    a.stream = model
    engine.CACHE_MARK = True
    try:
      a.messages = [{"role": "system", "content": "sys"}, {"role": "user", "content": "INSTRUCTION"}]
      for i in range(12):
        a.messages += [thinking_turn(100 + i), {"role": "tool", "tool_call_id": f"c{100 + i}", "content": "x" * 50}]
      opening, a.opening = a.messages[1:], []
      a.opening = opening
      await a.run()
    finally:
      engine.CACHE_MARK = False
    return a, sess, calls

  a21b, s21b, n21b = await notes_run("")
  check(n21b["notes"] == 1 and a21b.compact_after >= 480_000 and a21b.turn == 8, f"a notes call that comes back empty is not repeated on the next turns: {n21b['notes']} notes call in {a21b.turn} turns, next at {a21b.compact_after} tokens")
  check(n21b["choice"] == "auto" and n21b["tail"].endswith(engine.NO_TOOLS), "Claude's notes call keeps tool_choice auto and is told not to call a tool")
  a21c, _, n21c = await notes_run("NOTES")
  check(n21c["notes"] >= 1 and a21c.compact_after == 0 and any(isinstance(m.get("content"), str) and m["content"].startswith("Your notes") and "NOTES" in m["content"] for m in a21c.messages)
        and not any(m.get("tool_call_id") == "n" for m in a21c.messages), "notes with a tool call beside the text: the text is kept, the call is not run, and compaction works as before")

  # 21c. after a refused thinking block, later turns are stored without theirs
  async def refuse_once(a, messages, tool_choice):
    if a.turn == 3 and a.keep_thinking:
      raise engine.StreamBadRequest("messages.3.content.0: Invalid `signature` in `thinking` block. The block is bound to a different conversation.")
    r = tool_reply(a)
    if engine.NO_TOOLS in (messages[-1].get("content") or ""):
      r.text = "SUMMARY"
    return r

  a21d, s21d, _, _ = await claude_run(refuse_once, max_turns=5)
  check(not a21d.keep_thinking and not any(m.get("thinking_blocks") for m in a21d.messages) and a21d.turn == 5 and sum("refused a replayed block" in l for l in s21d.logs) == 1,
        "one refused thinking block: every block is dropped, the turns after it are stored without theirs, and the run goes on")
  a21e, _, _, _ = await claude_run(to_the_end, max_turns=3)
  check(sum(bool(m.get("thinking_blocks")) for m in a21e.messages) == 3, "without a refusal the thinking blocks stay on their turns")

  # 21d. timeouts: two in a row halve Claude's output limit, a silent stream is a timeout, and the time they took counts
  def timeout_error():
    return openai.APITimeoutError(request=httpx.Request("POST", "http://x/v1/chat/completions"))

  async def two_timeouts(a, messages, tool_choice):
    two_timeouts.n += 1
    if two_timeouts.n <= 2:
      raise timeout_error() if two_timeouts.n == 1 else engine.StreamTimeout("the stream went silent")
    two_timeouts.limits.append(a.output_limit())
    if two_timeouts.n == 3:  # a thinking-only turn at the output limit
      r = engine.Reply()
      r.finish = "length"
      return r
    return await to_the_end(a, messages, tool_choice)

  two_timeouts.n, two_timeouts.limits = 0, []
  a21f, s21f, _, _ = await claude_run(two_timeouts, max_turns=3)
  check(two_timeouts.limits[0] == 16_000 and a21f.output_ceiling == 16_000 and not a21f.raise_output and any("timed out" in l for l in s21f.logs),
        f"two timeouts in a row halve Claude's output limit, and a thinking-only turn does not raise it again: {two_timeouts.limits[:2]}")

  async def thinking_only(a, messages, tool_choice):
    thinking_only.n += 1
    if thinking_only.n <= 3:
      r = engine.Reply()
      r.finish = "length"
      return r
    return await to_the_end(a, messages, tool_choice)

  thinking_only.n = 0
  a21g, _, _, _ = await claude_run(thinking_only, max_turns=6)
  check(a21g.output_ceiling == 96_000, f"thinking-only turns raise the output limit to 96k at most (128k of silent thinking outlasts the timeout): {a21g.output_ceiling}")

  clock = {"t": 1000.0}
  real_monotonic = engine.time.monotonic

  async def always_timeout(a, messages, tool_choice):
    always_timeout.n += 1
    clock["t"] += 1700.0  # each call runs into MODEL_TIMEOUT_SEC
    raise timeout_error()

  always_timeout.n = 0
  engine.time.monotonic = lambda: clock["t"]
  try:
    a21h, s21h, t21h, _ = await claude_run(always_timeout, max_turns=6, budget=3600)
  finally:
    engine.time.monotonic = real_monotonic
  check(always_timeout.n == 3 and "APITimeoutError" in a21h.failure and t21h == "FALLBACK", f"a call that keeps timing out is given up after the retry budget, timeouts included: {always_timeout.n} attempts of 1700 s against 3600 s")

  class SilentStream:
    def __aiter__(self):
      return self

    async def __anext__(self):
      raise httpx.ReadTimeout("silent")

  class SilentCompletions:
    async def create(self, **kwargs):
      return SilentStream()

  a21i = engine.Agent(StubSession({}), "sys", [])
  real_client = engine.client
  engine.client = types.SimpleNamespace(chat=types.SimpleNamespace(completions=SilentCompletions()))
  try:
    try:
      await a21i.stream([{"role": "user", "content": "x"}], "auto", 0)
      got21 = None
    except Exception as exc:  # pylint: disable=broad-exception-caught
      got21 = exc
  finally:
    engine.client = real_client
  check(isinstance(got21, engine.StreamTimeout) and engine.timed_out(got21) and engine.retryable(got21), f"a stream that goes silent after it started is a retryable timeout, not a crash of the loop: {type(got21).__name__}")

  # 22. THINK_GUARD: a turn that ends at the output limit with no text and no call lowers the reasoning level
  class LogSession(StubSession):
    def __init__(self):
      super().__init__({})
      self.logs = []

    async def log(self, text):
      self.logs.append(text)

  async def think_run(guard: bool, start: str = "high"):
    sess = LogSession()
    a = engine.Agent(sess, "sys", [{"role": "user", "content": "INSTRUCTION"}], max_turns=12)
    a.effort = {"reasoning_effort": start}
    seen = []

    async def reasoning_only(messages, *args, **kwargs):
      seen.append((a.effort.get("reasoning_effort"), a.output_limit()))
      r = engine.Reply()
      if len(seen) in (1, 2):
        r.finish = "length"  # the whole limit went to hidden reasoning
        return r
      if len(seen) <= 9:
        r.finish = "tool_calls"
        r.calls[0] = {"id": f"c{a.turn}", "name": "mcp_find", "arguments": '{"query": "x"}', "extra": {}, "function_extra": {}}
        return r
      r.finish, r.text = "stop", "All done."
      return r

    a.stream = reasoning_only
    old = engine.THINK_GUARD
    engine.THINK_GUARD = guard
    try:
      text = await a.run()
    finally:
      engine.THINK_GUARD = old
    return a, sess, seen, text

  a22, s22, seen22, t22 = await think_run(True)
  check([e for e, _ in seen22[:4]] == ["high", "medium", "low", "low"], f"reasoning guard: each reasoning-only turn asks the next call for one level less: {[e for e, _ in seen22[:4]]}")
  check(a22.think_exhausted == 2 and sum("reasoning guard" in l for l in s22.logs) == 2 and "(2 so far)" in "".join(s22.logs), "reasoning guard: the transcript counts the turns lost to reasoning")
  check(any("hidden" in str(m.get("content")) and m["role"] == "user" for m in a22.messages), "reasoning guard: the model is told to act with a tool call, not to continue thinking")
  check(seen22[-1][0] == engine.EFFORT and t22 == "All done.", f"reasoning guard: the configured level returns after {engine.THINK_GUARD_HOLD} turns with tool calls: {seen22[-1][0]}")
  a22b, s22b, seen22b, _ = await think_run(False)
  check(a22b.think_exhausted == 0 and {e for e, _ in seen22b} == {"high"} and not any("reasoning guard" in l for l in s22b.logs), "THINK_GUARD=0: the level never changes (the loop as before)")
  a22c, s22c, seen22c, _ = await think_run(True, start="low")
  check([o for _, o in seen22c[:3]] == [32000, 16000, 8000] and a22c.think_exhausted == 2 and {e for e, _ in seen22c[:3]} == {"low"}, f"reasoning guard at the lowest level: the output limit is halved instead: {[o for _, o in seen22c[:3]]}")

  print(f"\n{len(FAILS)} failures")
  return 1 if FAILS else 0


if __name__ == "__main__":
  sys.exit(asyncio.run(main()))
