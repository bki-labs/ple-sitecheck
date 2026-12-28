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

"""ple-sitecheck: an engineering-task harness built around site-engineer habits.

Per task:
  1. triage      - list the files, probe the container's tooling, read the
                   brief (task.md), parse spreadsheets/PDFs/IFC/DXF in the
                   serve container and hand the model a compact inventory.
  2. checklist   - parse the deliverable paths and shapes from the brief
                   (regex), optionally refined by one cheap model call.
  3. work        - the tool-calling loop (engine.py) with a stable system
                   prompt, the brief, the inventory and the checklist in
                   front; progress nudges at fixed turns.
  4. verify      - when the model says it is done, open every deliverable,
                   parse it and compare it with the checklist; send findings
                   back (bounded repair rounds).
  5. review      - one engineering self-review round (units, magnitudes,
                   code values, assumptions written into the deliverable).
  6. summary     - a structured closing message for the rubric judge, with a
                   harness-written fallback so the run never ends without one.

Switches (submission.yaml `env`): CHECKLIST_LLM, ENG_REVIEW, MAX_REPAIRS,
TRIAGE, FIRST_DRAFT_TURN, MAX_TURNS, REASONING_EFFORT, COMPACT_AT_TOKENS,
CONTEXT_BUDGET_TOKENS, PLACEHOLDER_DELIVERABLES, and the engine's RETRY_*
and MIN_CALL_INTERVAL_SEC; TOOLBOX_PY and IFC_GEOM_CHECK (toolbox.py);
SELF_CHECK and SELF_CHECK_ROUNDS (selfcheck.py).

A run never ends early because the endpoint is rate limited or down: the
engine waits within the task's time budget. If the loop still ends without
the files, the harness verifies what exists, writes an honest placeholder at
each missing deliverable path (verify.placeholder_bytes) and says so in the
final message.
"""

from __future__ import annotations

import asyncio
import os
import re
import sys
import time
from typing import Any

import checklist as checklist_mod
import engine
import listpass
import selfcheck
import taskbridge
import toolbox
import triage
import verify

CHECKLIST_LLM = os.environ.get("CHECKLIST_LLM", "1") == "1"
ENG_REVIEW = os.environ.get("ENG_REVIEW", "1") == "1"
TRIAGE = os.environ.get("TRIAGE", "1") == "1"
# STARTER_CHECK: a deliverable still identical to the file the task shipped at its path counts as not done (verify.STARTERS)
STARTER_CHECK = os.environ.get("STARTER_CHECK", "1") == "1"
MAX_REPAIRS = int(os.environ.get("MAX_REPAIRS", "2"))
GRACE_TURNS = int(os.environ.get("GRACE_TURNS", "12"))
# tool-free answers while required deliverables are still missing get this
# many "continue" nudges before the harness gives up on the model
MAX_CONTINUES = int(os.environ.get("MAX_CONTINUES", "4"))
FIRST_DRAFT_TURN = int(os.environ.get("FIRST_DRAFT_TURN", "35"))
WRAP_UP_MINUTES = int(os.environ.get("WRAP_UP_MINUTES", "25"))
# the opening turn (system + instruction + brief + inventory + checklist) is
# trimmed to about this many tokens (4 chars per token), inventory first
CONTEXT_BUDGET_TOKENS = int(os.environ.get("CONTEXT_BUDGET_TOKENS", "10000"))
# at the end of a failed run, write an honest "not produced" file at each
# missing deliverable path (see verify.placeholder_bytes for the rules)
PLACEHOLDER_DELIVERABLES = os.environ.get("PLACEHOLDER_DELIVERABLES", "1") == "1"
# A/B switches for small models (off unless set; see DESIGN.md section 11):
# NOTES_PHASE: the model keeps a notes file (governing documents, every input
#   value with unit and source, the structure of each deliverable, the checks)
#   and is nudged whenever READ_SWEEP_TURNS turns pass without updating it;
#   the review round reads the notes back.
# VERIFY_TEMPLATE: deliverables are compared with the template files they are
#   modelled on (sheets, columns, row keys, layers, headings) at verify time.
NOTES_PHASE = os.environ.get("NOTES_PHASE", "0") == "1"
READ_SWEEP_TURNS = int(os.environ.get("READ_SWEEP_TURNS", "6"))
VERIFY_TEMPLATE = os.environ.get("VERIFY_TEMPLATE", "0") == "1"
NOTES_NAME = "harness_notes.md"
# Variant C switches (off unless set; DESIGN.md section 12):
# PROVENANCE_CHECK: at verify time every designation-like string in a tabular
#   deliverable is looked up in the project's input documents; the ones found
#   nowhere come back as UNSOURCED issues (one repair round each, bounded by
#   MAX_REPAIRS; each token flagged once).
# FINISH_GATE: a tool-free answer with most of the turn and time budget unused
#   gets a second-pass prompt with the harness's substance report (rows,
#   chars, pages, entities per deliverable), up to FINISH_GATE_PASSES times,
#   each only if the model did tool work since the previous pass.
# IO_HELPERS: ple_io.py (generic DXF/IFC/XLSX/PDF/DOCX/CSV readers) is copied
#   into the task container and advertised; ERROR_STREAK consecutive failing
#   bash calls append a hint to look the API up instead of guessing.
PROVENANCE_CHECK = os.environ.get("PROVENANCE_CHECK", "0") == "1"
FINISH_GATE = os.environ.get("FINISH_GATE", "0") == "1"
FINISH_GATE_PASSES = int(os.environ.get("FINISH_GATE_PASSES", "2"))
FINISH_GATE_TURN_FRACTION = float(os.environ.get("FINISH_GATE_TURN_FRACTION", "0.75"))
FINISH_GATE_MINUTES = int(os.environ.get("FINISH_GATE_MINUTES", "45"))
IO_HELPERS = os.environ.get("IO_HELPERS", "0") == "1"
HELPER_PATH = os.environ.get("HELPER_PATH", "/tmp/ple_io.py")
ERROR_STREAK = int(os.environ.get("ERROR_STREAK", "3"))
# Variant D switches (off unless set; DESIGN.md section 13):
# IO_WRITERS: the helper's tested writers (DXF with layers, workbook values,
#   zip) are listed in the opening next to the readers (needs IO_HELPERS).
# DXF_LAYER_CHECK: a required drawing layer passes verification when entities
#   sit on it; the finding names the layers that hold nothing, the ones the
#   table lacks, and the two ezdxf calls that fix it.
# VALUE_CHECK: at verify time, columns with a header and no values, text in
#   cells whose header or key names a unit, and duplicate row keys come back
#   as VALUES issues (one repair round each, bounded by MAX_REPAIRS).
# READBACK: the review prompt and the second-pass prompt carry the model's
#   own numbers (key/value sheets in full, min..max per unit-bearing column).
IO_WRITERS = os.environ.get("IO_WRITERS", "0") == "1"
DXF_LAYER_CHECK = os.environ.get("DXF_LAYER_CHECK", "0") == "1"
VALUE_CHECK = os.environ.get("VALUE_CHECK", "0") == "1"
READBACK = os.environ.get("READBACK", "0") == "1"
# Variant E switches (all off by default; DESIGN.md section 14): what the N=3 free runs lost to the loop itself.
#   ARCHIVE_SALVAGE: a zip deliverable that is missing while its member files are on disk is packed by the harness
#     (at the turn budget and at the end of the run) instead of being replaced by a placeholder.
#   STALL_NUDGE: a tool-free reply that only announces the next step ("Now let me read X:") is not a final answer;
#     and "deliverables missing" nudges do not run out while the model keeps working and time remains.
#   TURN_EXTEND_ROUNDS x TURN_EXTEND_TURNS: when the turn budget ends with most of the task's time unused or with
#     verifier findings open, the harness verifies, reports, and grants more turns (0 rounds = the old behaviour).
ARCHIVE_SALVAGE = os.environ.get("ARCHIVE_SALVAGE", "0") == "1"
STALL_NUDGE = os.environ.get("STALL_NUDGE", "0") == "1"
STALL_MAX = int(os.environ.get("STALL_MAX", "3"))
TURN_EXTEND_ROUNDS = int(os.environ.get("TURN_EXTEND_ROUNDS", "0"))
TURN_EXTEND_TURNS = int(os.environ.get("TURN_EXTEND_TURNS", "40"))
TURN_EXTEND_TIME_SHARE = float(os.environ.get("TURN_EXTEND_TIME_SHARE", "0.5"))
# h9 switches (on by default; "0" switches one off for an ablation; analysis: REPORT.md of 2026-12-22):
#   DRAFT_GATE: at fixed shares of the turn budget (DRAFT_GATE_TURNS) and of the task's time (DRAFT_GATE_TIME) the
#     harness opens the deliverables itself and tells the model which are missing, empty, corrupt, still the task's
#     starter stub, or (in an archive) not packed; under WRAP_UP_MINUTES it repeats that every turn. The h8 checks
#     ran only when the model answered without a tool or at MAX_TURNS, which a slow run never reaches.
#   STARTER_GATE: starter files are named in the opening checklist and an UNCHANGED starter blocks a finish like a
#     missing file (needs STARTER_CHECK).
#   ARCHIVE_REPACK: verify reports archive entries older than the loose file next to them (STALE) and members that
#     are on disk but not packed; at the turn budget and at the end of the run the harness packs them itself.
#   THIN_CHECK: a document far too small to be the finished deliverable is reported as THIN (once per file).
#   TURN_EXTEND_PROPORTIONAL: an extension is sized to the time that is left at the run's own pace (at most
#     TURN_EXTEND_MAX turns) and is granted while TURN_EXTEND_MIN_SHARE of the time remains.
#   (checklist.py: ZIP_MEMBERS, CONSTRAINT_ECHO)
DRAFT_GATE = os.environ.get("DRAFT_GATE", "1") == "1"
DRAFT_GATE_TURNS = [float(x) for x in os.environ.get("DRAFT_GATE_TURNS", "0.25,0.5,0.75").split(",") if x.strip()]
DRAFT_GATE_TIME = [float(x) for x in os.environ.get("DRAFT_GATE_TIME", "0.25,0.5,0.7").split(",") if x.strip()]
STARTER_GATE = os.environ.get("STARTER_GATE", "1") == "1"
ARCHIVE_REPACK = os.environ.get("ARCHIVE_REPACK", "1") == "1"
THIN_CHECK = os.environ.get("THIN_CHECK", "1") == "1"
TURN_EXTEND_PROPORTIONAL = os.environ.get("TURN_EXTEND_PROPORTIONAL", "1") == "1"
TURN_EXTEND_MAX = int(os.environ.get("TURN_EXTEND_MAX", str(2 * TURN_EXTEND_TURNS)))
TURN_EXTEND_MIN_SHARE = float(os.environ.get("TURN_EXTEND_MIN_SHARE", "0.15"))
verify.LAYER_ENTITIES = DXF_LAYER_CHECK
verify.THIN_CHECK = THIN_CHECK
# Round 4 switches (off unless set; DESIGN.md section 15):
#   TOOLBOX_PY: the `toolbox_py` tool runs model-written Python in the serve container's interpreter (ifcopenshell,
#     ezdxf, pymupdf, ...), in a scratch directory with time, memory and output limits; inputs are copied in from the
#     task container, outputs are copied back only under the task's output folder (toolbox.py).
#   IFC_GEOM_CHECK: an IFC deliverable is opened from disk and its solids are extracted in a child process; a file
#     the geometry kernel cannot read comes back as a finding instead of "ok".
#   SELF_CHECK: the model keeps a self-check file (one row per hard constraint of the brief: measured value, limit,
#     pass) computed by its own script on the delivered files; a finish is refused while the file is missing, a row is
#     not met, or a deliverable is newer than the file, SELF_CHECK_ROUNDS times at most (selfcheck.py). With it, a
#     data deliverable that holds a script or the wrong format is CORRUPT (the format gate).
TOOLBOX_PY = toolbox.ENABLED
SELF_CHECK = selfcheck.ENABLED
# ORACLE_USE: a task that ships oracle_client.py (the grader's own checker, a metered call budget, graded on the best
#   checked model) gets a rule to use it, and the finish is refused ORACLE_NUDGES times while it was never called.
ORACLE_USE = os.environ.get("ORACLE_USE", "1") == "1"
ORACLE_NUDGES = int(os.environ.get("ORACLE_NUDGES", "2"))
ORACLE_RULE = (
    "- Official verifier: this task ships `{path}`, the grader's own checker with a fixed call budget (its docstring"
    " gives the count). The grade is the BEST model among every checked one plus your final file, so a check never"
    " hurts. As soon as a first complete deliverable exists, run `python3 {path} <deliverable path>`, read the verdict"
    " and the failing items, fix them, and check again. Spend calls on fixing the hard gates first and keep 2-3 calls"
    " for the last version. Do not finish without a checked version, nor while the last verdict names a failing item"
    " you can still fix."
)
ORACLE_PROMPT = (
    "[harness: you have not called the official verifier `{path}` yet. It is the grader's own check, and the best"
    " checked model counts toward your grade. Run `python3 {path} <deliverable path>` now, read the verdict, fix every"
    " failing item it names, check again, then finish.]"
)
verify.FORMAT_GATE = SELF_CHECK
IFC_GEOM_CHECK = os.environ.get("IFC_GEOM_CHECK", "0") == "1"
verify.IFC_GEOM = IFC_GEOM_CHECK
# CLASH_CHECK: overlapping solids are a verify finding when the brief asks for a clash-free model (verify.py)
CLASH_CHECK = os.environ.get("CLASH_CHECK", "1") == "1"

SYSTEM = """You are a senior engineer (civil/structural/mechanical/electrical as the task needs) with site experience, \
working on one engineering task inside a Linux container. Your tools act inside that container: bash (starts in \
{workdir}), read_file, write_file and edit_file. There is no internet access.

How you work:
- Read the whole brief and the harness's file inventory first. Open the governing documents before computing; when \
documents conflict, decide which governs (latest revision, transmittal, hierarchy stated in the brief) and record why.
- Callouts, schedules, revision clouds and notes carry the numbers: read drawings' text entities and tables, not only \
titles. Check every number you take from a document against its units and the clause it comes from.
- Compute with code, never by hand. Carry units explicitly. After each result, sanity-check its order of magnitude \
against engineering experience (loads, stresses, flows, voltages, costs) and against values stated in the project \
documents; investigate anything surprising.
- Write every deliverable exactly at the path, name and format the brief asks for, using real file formats produced \
by code (openpyxl, python-docx, ezdxf, ifcopenshell, ...). Write a first complete version early, then improve it in \
place. Spreadsheets: write computed VALUES into cells (a grader reading values sees None for uncached formulas); keep \
sheet and column names exactly as specified.
- Deliverables must state their basis: the governing documents and clauses, the assumptions you made, the inputs you \
used, and any limitation. A reviewer should be able to trace every number.
- Use the task's own tools (MCP functions or helper scripts under the workspace) when the brief points to project \
applications (documents, spreadsheets, email, CAD) that live there.
- Keep tool outputs small: print summaries, head/tail, and counts rather than whole files.
- Budget: the time and the number of model turns left are shown after each tool result. Leave margin to verify and \
to write the summary.

When the work is complete, answer WITHOUT calling a tool. The harness then opens every deliverable and reports what it \
finds; fix anything it reports. Your final answer is read by the grader together with the files."""

CONTEXT = """{brief}## Deliverable checklist (parsed from the brief{how}; the harness verifies these paths before you finish)
{checklist}

{inventory}

## Working rules for this run
- Decide the governing documents first and list them in your first message with one line each.
- Write a first complete version of every deliverable by turn {first_draft}; iterate after that.
- Before you answer without a tool call, re-open each deliverable and confirm its content and format."""

NOTES_RULES = """
## Working method (required): the notes file `{notes}`
1. Before you compute anything, create `{notes}` with write_file and keep it current. It holds: (a) the governing \
documents you chose, with revision and why the others are set aside; (b) every input value you will use, with its unit \
and its source (file and page / sheet and cell / entity or clause); (c) for each deliverable, its exact structure as the \
brief and the templates give it: sheets, columns, the rows or keys to fill, layers, sections; (d) the checks you will \
run on the result.
2. Read for a purpose: before each read_file, know which value or structure you are after, and append it to the notes \
right after. Do not go more than {sweep} turns without updating the notes. A long document is shown cut: extract the \
part you need with python3 in bash (a page range, one sheet, a search for a term) instead of reading it whole again.
3. Never type a number into code from memory. Every constant in your scripts comes from the notes, with its source in \
a comment next to it. When a value is not in the documents, write the assumption in the notes and in the deliverable.
4. Build the deliverables one at a time: write the script, run it, open the result, compare it with the structure in \
the notes, then move to the next one. Only then answer without a tool call."""

NOTES_NUDGE = (
    "[harness: {n} turns without updating `{notes}`. Record now what you have extracted so far (values with units"
    " and sources; the structure of each deliverable; open questions), then continue.]"
)

REVIEW_NOTES = """Your notes file `{notes}` reads:
{notes_text}

Check every value the deliverables use against these notes and the source documents; a value that is not in the notes \
needs its source added, or an assumption stated in the deliverable.

"""

REVIEW_NO_NOTES = """You never wrote the notes file `{notes}`. Write it now from the source documents (governing \
documents; every input value with unit and source; the structure of each deliverable), then check the deliverables \
against it.

"""

VERIFY_FEEDBACK = """The harness opened your deliverables. {ok}

It found these problems, which the grader would also see:
{issues}

Fix them now (write or correct the files at exactly those paths), re-open them to confirm, and then answer again \
with your final summary. Do not stop before every item above is resolved or explained."""

REVIEW_PROMPT = """The deliverables exist and parse. {ok}

Before you finish, do one engineering review pass as the checking engineer, using your tools:
1. Re-derive the 3 to 5 numbers that drive the result (loads, capacities, flows, ratings, quantities, costs) and \
compare them with what the deliverables state. Check units and order of magnitude on each.
2. Cross-check against the governing documents: the clause, table or schedule each value comes from, and that no \
superseded revision was used.
3. Make sure each deliverable states its basis: governing documents, assumptions, inputs, limitations. Add an \
assumptions/basis section (or sheet, or notes) where the format allows and the brief does not forbid it.
4. Confirm names, sheet names, column headers, layers, dates, signatories and file paths match the brief exactly.
Fix what you find, then answer with your final summary in this structure:
- Deliverables: each file with its full path and one line on what it contains.
- Key results: the governing numbers with units (and the demand/capacity or pass/fail they imply).
- Basis: governing documents and clauses used; documents set aside and why.
- Assumptions and judgement calls: each one with its effect on the result.
- Checks performed: what you verified and how.
- Open items / limitations: anything the reader must know before relying on the result."""

FINAL_PROMPT = """{why} Stop working now and answer without calling a tool. Give the final summary in this structure: \
Deliverables (each path and what it holds); Key results (numbers with units); Basis (governing documents and clauses); \
Assumptions and judgement calls; Checks performed; Open items. Be specific; this answer is graded with the files."""

CONTINUE_PROMPT = """You answered without calling a tool, but the task is not done: these required deliverables do not \
exist yet (or are empty/corrupt):
{missing}

Do not describe a plan; carry it out with your tools now (bash, write_file, edit_file; python3 with the libraries the \
tooling probe listed). Write each file at exactly its path, confirm it exists, then continue improving it. Answer \
without a tool call only when every deliverable is written. (continue nudge {n} of {max})"""

GRACE_PROMPT = """The turn budget is used up, but these required deliverables are still missing or broken:
{issues}

You have {extra} more turns, for this only: write the simplest complete version of each missing file at exactly its \
path (plain values, no optional refinements), confirm it exists, then answer without a tool call with your summary."""

PROVENANCE_RULE = """
- Designations you take from a catalogue, schedule, drawing or template (product codes, types, patterns, grades, \
sizes, options) must be copied exactly as the document writes them, as a combination the document tabulates. When \
you finish, the harness looks every designation in your tables up in the project documents and reports those it \
cannot find."""

HELPER_RULES = """
## Reading project files: a tested helper is in the container (use it before writing your own parser)
- `python3 {helper} dxf PATH [--layer L] [--type LINE|LWPOLYLINE|TEXT|INSERT] [--find TEXT] [--limit N]`: entities \
with layer, type, coordinates, text; the summary line gives entities per layer and the drawing units.
- `python3 {helper} xlsx PATH [--sheet S] [--rows N] [--find TEXT]`: cached cell values as TSV, every sheet.
- `python3 {helper} pdf PATH [--pages a-b] [--tables]`: text per page; `--tables` extracts tables as rows.
- `python3 {helper} ifc PATH [--type IfcWall] [--find TEXT] [--limit N]`: entities with name, tag, placement origin, \
property sets; the summary line gives units and entity counts.
- `python3 {helper} docx|csv|info PATH`; `python3 {helper} grep PATH_OR_DIR REGEX` searches any format, recursively.
- In your own scripts: `import sys; sys.path.insert(0, "{helper_dir}"); import ple_io` then `ple_io.dxf_entities(path, \
layer=None)`, `ple_io.xlsx_rows(path)`, `ple_io.pdf_text(path, "3-5")`, `ple_io.pdf_tables(path)`, \
`ple_io.ifc_entities(path, "IfcWall")`, `ple_io.docx_text(path)`, `ple_io.csv_rows(path)`, `ple_io.text_of(path)`.
- When a library call fails, look the API up (`python3 -c "import ezdxf, inspect; help(ezdxf.readfile)"`, \
`print(dir(obj))`) instead of guessing another attribute name."""

WRITER_RULES = """
- Writing files (tested; use these instead of guessing library calls): `python3 {helper} write-dxf SPEC.json OUT.dxf` \
where SPEC is {{"units": 2, "entities": [{{"type": "LWPOLYLINE", "layer": "L1", "points": [[0,0],[10,0],[10,5]], \
"closed": true}}, {{"type": "LINE", "layer": "L2", "start": [0,0], "end": [5,5]}}, {{"type": "CIRCLE", "layer": "L2", \
"center": [1,1], "radius": 0.5}}, {{"type": "TEXT", "layer": "L3", "text": "A1", "insert": [2,2], "height": 0.5}}]}} \
(layers are created in the layer table; units 1=in 2=ft 4=mm 6=m); `python3 {helper} write-xlsx SPEC.json OUT.xlsx` \
where SPEC is {{"SheetName": [["header1", "header2"], [1, 2.5]]}} (values, header row first); \
`python3 {helper} write-zip OUT.zip FILE...` (files at the zip root). In Python: `ple_io.dxf_write(path, entities, \
units=2)`, `ple_io.xlsx_write(path, sheets)`, `ple_io.zip_write(path, files)`; read a file back with the readers \
above after writing it."""

READBACK_BLOCK = """What the harness read back from your tables (your own numbers; check each one's unit and order of \
magnitude against the source documents and the catalogue or schedule values they come from, and that each key holds \
the quantity its name says):
{readback}

"""

ERROR_STREAK_HINT = (
    "[harness: {n} failing commands in a row. Do not guess another attribute or function name: read the error, then"
    " run `help(...)`/`print(dir(obj))` on the object, or use the tested helper `python3 {helper} ...` from the"
    " opening message to read the file.]"
)

SECOND_PASS_PROMPT = """The deliverables exist and parse, but you have used only {turn} of {max_turns} turns and about \
{minutes} minutes remain, and the grader scores engineering content, not file shape. What the harness measured in each \
deliverable (thinnest first):
{substance}

Make a second pass now (pass {n} of {max}), with your tools:
1. Start with the thinnest item above. A schedule, register or zone table with a handful of rows rarely covers every \
zone, line, member, scenario, load case, requirement or clause the brief and the project documents list: enumerate \
them from the documents with code and fill a row for each; where the brief lists scenarios or cases, every one needs \
its row.
2. For every designation (product, type, pattern, grade, size) and every input constant in your scripts, open the \
document it comes from and copy the value exactly as written there, as a tabulated combination; replace anything \
typed from memory, and record the source next to it in the deliverable.
3. Re-derive the governing numbers from the source data with code and compare them with what the files state; fix \
every disagreement. Check geometry against the latest revision and the measured (as-built, survey, scan, model) data \
where the documents disagree.
4. Re-open each deliverable after writing it. Then answer again with your final summary."""

STALL_PROMPT = """You announced a next step but called no tool, so nothing happened: "{tail}"
Carry that step out now with a tool call. Answer without a tool call only when the work is finished, and then with \
the final summary, not with a plan."""
EXTEND_PROMPT = """The planned turn budget is used, but about {minutes} minutes of the task's time remain, so you \
have {extra} more turns (extension {n} of {max}). The harness opened your deliverables just now. {ok}
{issues}
Use the turns in this order: 1. make sure every required deliverable is on disk at exactly its path, complete, and \
(for an archive) re-packed from the latest files; 2. fix the problems listed above; 3. finish the step you were on. \
Then answer without a tool call with your final summary. Do not start optional new work."""
DRAFT_GATE_OPEN = """
[harness checkpoint ({label}): the harness opened the deliverable paths just now. NOT DELIVERED YET:
{issues}
Stop reading and analysing. Your next tool calls must write a complete first version of each item above at exactly \
its path (provisional values are acceptable; an archive holds every member, packed again after each change), confirm \
it exists, and only then go back to improving it in place. A run that ends without these files scores zero.{other}{rules}]"""
DRAFT_GATE_OK = """
[harness checkpoint ({label}): every deliverable is on disk and parses.{other}{rules}
Keep improving the content in place, and re-pack an archive after every change to a file inside it.]"""
DRAFT_GATE_WRAP = """
[harness: {minutes} minutes left and still NOT DELIVERED:
{issues}
Write these now, in their simplest complete form, before anything else.]"""
STARTER_NOTE = (
    "a starter file of the task is at this path now ({size} bytes): it counts as NOT delivered until you replace it"
    " with your own result"
)
_INTENT_RE = re.compile(
    r"^(?:now[, ]+|next[, ]+|ok(?:ay)?[,.]? +|so[, ]+|first[, ]+|then[, ]+)*"
    r"(?:let me|let's|i'll|i will|i need to|i am going to|i'm going to|i should|time to)\b", re.I
)


def announces_step(text: str) -> str:
  """The closing sentence of a tool-free reply when it only announces work to come ("Let me fix that:"), else ""."""
  text = (text or "").strip()
  if not text or len(text) > 1500:
    return ""
  if text.count("\n## ") >= 2 or text.count("\n|") >= 3:
    return ""  # a structured summary, not a plan
  last = [l.strip() for l in text.splitlines() if l.strip()][-1]
  tail = re.split(r"(?<=[.!?])\s+", last)[-1].strip()
  if last.endswith(":") or _INTENT_RE.match(tail):
    return tail[:200]
  return ""


CHECKLIST_SYSTEM = "You extract a precise deliverable checklist from an engineering brief and answer only with JSON."


class SiteHooks(engine.Hooks):
  """Verification, review and wrap-up behaviour around the engine loop."""

  def __init__(self, session: taskbridge.Session, cl: checklist_mod.Checklist, notes_path: str = "",
               files: list[tuple[int, str]] | None = None):
    self.session = session
    self.cl = cl
    self.repairs = 0
    self.reviewed = False
    self.last_report: verify.Report | None = None
    self.nudged_draft = False
    self.nudged_wrap = False
    self.graced = False
    self.continues = 0
    # NOTES_PHASE: the notes file, turns since the model last touched it, and
    # whether a tool call of the current turn touched it
    self.notes_path = notes_path
    self.since_notes = 0
    self.touched_notes = False
    self.notes_nudges = 0
    # PROVENANCE_CHECK: the input listing (from triage), the corpus built from
    # it on first use, and the tokens already reported
    self.files = files or []
    self.corpus: verify.Corpus | None = None
    self.flagged: set[str] = set()
    # VALUE_CHECK: the findings already reported
    self.flagged_values: set[str] = set()
    # FINISH_GATE: passes sent, and tool calls since the last one
    self.gate_passes = 0
    self.tools_since_gate = 1
    # IO_HELPERS: consecutive failing bash calls, and the turn of the last hint
    self.err_streak = 0
    self.last_err_hint = -10**6
    # variant E: consecutive announced-step replies, tool calls since the last "deliverables missing" nudge, turn
    # extensions granted, the task's time at the start, and what the harness packed itself
    self.stalls = 0
    self.tools_since_continue = 0
    self.continue_total = 0
    self.extends = 0
    self.total_time = session.time_left()
    self.assembled: list[str] = []
    # h9 DRAFT_GATE: the checkpoints already passed (turn shares, time shares), whether the last one found
    # something not delivered, whether the wrap-up check ran, and the gate's log for the tests
    self.gate_turn_idx = 0
    self.gate_time_idx = 0
    self.gate_open = False
    self.gate_wrapped = False
    self.gates = 0
    # THIN_CHECK: the files already reported as thin (each is reported once)
    self.flagged_thin: set[str] = set()
    # SELF_CHECK: rounds the finish was refused, and the state last read (ok, missing, invalid, empty, failing, stale)
    self.sc_rounds = 0
    self.sc_state = ""
    # ORACLE_USE: the verifier client of the task (set by run), calls seen, finish refusals
    self.oracle = ""
    self.oracle_calls = 0
    self.oracle_nudges = 0

  def on_tool(self, name: str, args: dict[str, Any], result: str) -> None:
    self.tools_since_gate += 1
    self.tools_since_continue += 1
    self.stalls = 0
    if self.oracle and name in ("bash", "toolbox_py") and "oracle_client" in str(args):
      self.oracle_calls += 1
    if name in ("bash", "toolbox_py"):
      head = (result or "")[:40]
      failed = (head.startswith("exit code") and not head.startswith("exit code 0")) or "Traceback (most recent call last)" in (result or "")
      self.err_streak = self.err_streak + 1 if failed else 0
    if not self.notes_path:
      return
    target = str(args.get("path") or "") if name in ("write_file", "edit_file") else ""
    command = str(args.get("command") or "") if name == "bash" else ""
    notes = self.notes_path.rsplit("/", 1)[-1]
    if (target and (target == self.notes_path or target.endswith("/" + notes) or target == notes)) or (
        command and notes in command and (">" in command or "open(" in command or "tee" in command)
    ):
      self.touched_notes = True

  async def on_final(self, text: str, turn: int) -> str | None:
    if STALL_NUDGE and self.stalls < STALL_MAX:
      tail = announces_step(text)
      if tail:
        self.stalls += 1
        await self.session.log(f"stall: announced step without a tool call ({self.stalls}/{STALL_MAX}) at turn {turn}")
        return STALL_PROMPT.format(tail=tail)
    report = await verify.verify(self.session, self.cl)
    if ARCHIVE_REPACK:
      await verify.archive_state(self.session, self.cl, report)
    self._thin_once(report)
    self.last_report = report
    self.session.final_message = compose_final(text, report)
    await self.session.log(
        f"verify: {len(report.ok)} ok, {len(report.issues)} issues after turn {turn}"
    )
    ok = ("Checked: " + "; ".join(report.ok[:8])) if report.ok else ""
    blocking = blocking_issues(report)
    if blocking and STALL_NUDGE and self.continues >= MAX_CONTINUES and self.tools_since_continue > 0 \
        and self.continue_total < 6 * MAX_CONTINUES:
      # the model is still working between the nudges: giving up now ends the run with nothing on disk
      self.continues = MAX_CONTINUES - 1
    if blocking and self.continues < MAX_CONTINUES:
      # the model stopped (a plan, a question, a partial answer) before the
      # files exist: that is not a finish, and it does not use a repair round
      self.continues += 1
      self.tools_since_continue = 0
      self.continue_total += 1
      await self.session.log(f"nudge: continue {self.continues}/{MAX_CONTINUES}, {len(blocking)} deliverables missing")
      return CONTINUE_PROMPT.format(
          missing="\n".join(f"- {i}" for i in blocking[:10]), n=self.continues, max=MAX_CONTINUES
      )
    if PROVENANCE_CHECK and not blocking and self.repairs < MAX_REPAIRS and report.tokens:
      await self._provenance(report)
    if VALUE_CHECK and not blocking and self.repairs < MAX_REPAIRS and report.tables:
      found = [i for i in verify.value_issues(report) if i not in self.flagged_values]
      if len(found) > 1:  # the last line is the explanation
        self.flagged_values.update(found[:-1])
        await self.session.log(f"values: {len(found) - 1} finding(s): " + "; ".join(found[:-1])[:600])
        report.issues.extend(found)
    if report.issues and self.repairs < MAX_REPAIRS:
      self.repairs += 1
      return VERIFY_FEEDBACK.format(
          ok=ok, issues="\n".join(f"- {i}" for i in report.issues[:12])
      ) + self._rules()
    if self.oracle and not self.oracle_calls and not blocking and self.oracle_nudges < ORACLE_NUDGES:
      self.oracle_nudges += 1
      await self.session.log(f"oracle: finish refused {self.oracle_nudges}/{ORACLE_NUDGES} at turn {turn}: never called")
      return ORACLE_PROMPT.format(path=self.oracle)
    if SELF_CHECK and not blocking and self.sc_rounds < selfcheck.ROUNDS and self._time_for_selfcheck():
      state, lines, rows = await self._selfcheck()
      if state not in ("ok", "unread"):
        self.sc_rounds += 1
        await self.session.log(
            f"selfcheck: round {self.sc_rounds}/{selfcheck.ROUNDS} at turn {turn}: {state}"
            + (": " + "; ".join(lines)[:500] if lines else "")
        )
        return selfcheck.prompt(state, lines, self.sc_rounds, selfcheck.ROUNDS, self.cl.requirements)
      if state == "ok":
        await self.session.log(
            f"selfcheck: {rows} check(s), all met" if rows else f"selfcheck: {'; '.join(lines)[:300]}"
        )
    if ENG_REVIEW and not self.reviewed and self._time_for_review():
      self.reviewed = True
      readback = self._readback(report)
      if readback:
        await self.session.log(f"readback: {readback.count(chr(10))} line(s) in front of the review prompt")
      return (await self._notes_preface()) + readback + REVIEW_PROMPT.format(ok=ok) + self._rules()
    if FINISH_GATE and self.gate_passes < FINISH_GATE_PASSES and self.tools_since_gate > 0 and self._gate_open(turn):
      self.gate_passes += 1
      self.tools_since_gate = 0
      left = self.session.time_left()
      minutes = int(left // 60) if left is not None else 0
      await self.session.log(f"finish gate: pass {self.gate_passes}/{FINISH_GATE_PASSES} at turn {turn}, {minutes} min left")
      return SECOND_PASS_PROMPT.format(
          turn=turn, max_turns=engine.MAX_TURNS, minutes=minutes, substance=verify.substance_lines(report),
          n=self.gate_passes, max=FINISH_GATE_PASSES,
      ) + ("\n\n" + self._readback(report).rstrip() if READBACK else "")
    return None

  def _rules(self) -> str:
    """CONSTRAINT_ECHO: the brief's method/format rules, shown again with every checkpoint and verify round."""
    block = self.cl.constraints_block() if checklist_mod.CONSTRAINT_ECHO else ""
    return ("\n\n" + block) if block else ""

  def _thin_once(self, report: verify.Report) -> None:
    """THIN is advice: each file is reported once, so a short file the brief wants short costs one round at most."""
    keep = []
    for issue in report.issues:
      if issue.startswith(verify.THIN + ":"):
        key = issue.split(": ", 2)[1] if issue.count(": ") >= 2 else issue
        if key in self.flagged_thin:
          continue
        self.flagged_thin.add(key)
      keep.append(issue)
    report.issues[:] = keep

  def _gate_due(self, turn: int, left: float | None) -> str:
    """The checkpoint reached at this turn ("" when none): a share of the turn budget, a share of the task's
    time, the start of the wrap-up window, or every turn inside it while something is still not delivered."""
    label = ""
    while self.gate_turn_idx < len(DRAFT_GATE_TURNS) and turn >= DRAFT_GATE_TURNS[self.gate_turn_idx] * engine.MAX_TURNS:
      self.gate_turn_idx += 1
      label = f"turn {turn}"
    if left is not None and self.total_time:
      used = 1 - left / self.total_time
      while self.gate_time_idx < len(DRAFT_GATE_TIME) and used >= DRAFT_GATE_TIME[self.gate_time_idx]:
        self.gate_time_idx += 1
        label = f"{used:.0%} of the time used, turn {turn}"
      if left < WRAP_UP_MINUTES * 60 and (self.gate_open or not self.gate_wrapped):
        self.gate_wrapped = True
        label = label or "wrap-up"
    return label

  async def checkpoint(self, turn: int, left: float | None) -> str:
    """DRAFT_GATE: opens the deliverables at each checkpoint and demands the ones that are not there."""
    if not DRAFT_GATE or not self.cl.deliverables:
      return ""
    label = self._gate_due(turn, left)
    if not label:
      return ""
    try:
      report = await verify.verify(self.session, self.cl, quick=True)
      if ARCHIVE_REPACK:
        await verify.archive_state(self.session, self.cl, report)
    except taskbridge.TaskError as exc:
      await self.session.log(f"draft gate: could not check at {label}: {exc}")
      return ""
    self.gates += 1
    open_ = verify.not_delivered(report)
    self.gate_open = bool(open_)
    rest = [i for i in report.issues if i not in open_ and not i.startswith((verify.UNSOURCED, verify.VALUES))]
    await self.session.log(
        f"draft gate: {label}: {len(open_)} not delivered, {len(rest)} other finding(s), {len(report.ok)} ok"
        + ("; " + "; ".join(i[:110] for i in open_[:4]) if open_ else "")
    )
    if label == "wrap-up" and self.gates > 1:
      if not open_:
        return ""
      return DRAFT_GATE_WRAP.format(
          minutes=int(left // 60) if left is not None else "few", issues="\n".join(f"- {i}" for i in open_[:8])
      )
    other = (
        "\nOther findings so far, which the grader would also see:\n" + "\n".join(f"- {i}" for i in rest[:6])
    ) if rest else ""
    rules = self._rules().replace("\n\n", "\n", 1)
    if open_:
      return DRAFT_GATE_OPEN.format(label=label, issues="\n".join(f"- {i}" for i in open_[:10]), other=other, rules=rules)
    return DRAFT_GATE_OK.format(label=label, other=other, rules=rules)

  async def _selfcheck(self) -> tuple[str, list[str], int]:
    """SELF_CHECK: reads the model's self-check file; (state, detail lines, rows). `unread` when it cannot be read."""
    import base64  # pylint: disable=g-import-not-at-top

    try:
      res = await self.session.read_result(selfcheck.PATH)
    except taskbridge.TaskError:
      self.sc_state = "unread"
      return "unread", [], 0
    data = None
    if res.get("ok") and int(res.get("size") or 0) > 0 and not res.get("truncated"):
      data = base64.b64decode(res.get("content_b64") or "")
    newer: list[str] = []
    paths = [d.path for d in self.cl.deliverables if d.kind != "dir" and not d.path.endswith("/")]
    if data is not None and paths:
      try:
        out = await self.session.exec(selfcheck.stat_command([selfcheck.PATH] + paths), timeout_sec=30)
        newer = selfcheck.stale(str(out.get("output") or ""), selfcheck.PATH, paths)
      except taskbridge.TaskError:
        newer = []
    state, lines, rows = selfcheck.assess(data, newer)
    self.sc_state = state
    return state, lines, rows

  def _time_for_selfcheck(self) -> bool:
    left = self.session.time_left()
    return left is None or left > selfcheck.MIN_MINUTES * 60

  def _readback(self, report: verify.Report) -> str:
    """READBACK: the model's own numbers in front of the review and second-pass prompts."""
    if not READBACK or not report.tables:
      return ""
    lines = verify.readback_lines(report)
    return READBACK_BLOCK.format(readback=lines) if lines else ""

  async def _provenance(self, report: verify.Report) -> None:
    """Looks the deliverables' designations up in the input documents (corpus built once)."""
    if self.corpus is None:
      exclude = [d.path for d in self.cl.deliverables] + [self.notes_path]
      try:
        self.corpus = await verify.build_corpus(self.session, self.files, exclude)
      except (taskbridge.TaskError, taskbridge.Cancelled):
        return
      await self.session.log(f"provenance: corpus of {self.corpus.files} input files, {self.corpus.chars} chars, {len(self.corpus.tokens)} tokens")
    found = verify.provenance_issues(report, self.corpus, self.flagged)
    if found:
      await self.session.log(f"provenance: {len(found) - 1} unsourced designation(s): " + "; ".join(found[:-1])[:600])
      report.issues.extend(found)
    else:
      report.ok.append(f"every designation in the tables ({len(report.tokens)} distinct) appears in a project document")

  def _gate_open(self, turn: int) -> bool:
    left = self.session.time_left()
    if left is not None and left < FINISH_GATE_MINUTES * 60:
      return False
    return turn < FINISH_GATE_TURN_FRACTION * engine.MAX_TURNS

  async def _notes_preface(self) -> str:
    """The model's own notes (or the fact that there are none) in front of the review prompt."""
    if not self.notes_path:
      return ""
    try:
      res = await self.session.read_result(self.notes_path)
    except taskbridge.TaskError:
      return ""
    if not res.get("ok") or int(res.get("size") or 0) == 0:
      return REVIEW_NO_NOTES.format(notes=self.notes_path)
    import base64  # pylint: disable=g-import-not-at-top
    text = base64.b64decode(res.get("content_b64") or "").decode("utf-8", "replace").strip()
    if len(text) > 6000:
      text = text[:6000] + "\n[... cut; the file holds the rest]"
    return REVIEW_NOTES.format(notes=self.notes_path, notes_text=text)

  async def on_budget(self, turn: int) -> tuple[int, str | None]:
    """Grace turns when the budget ends with deliverables missing (once); turn extensions (TURN_EXTEND_ROUNDS)."""
    if not self.cl.deliverables:
      return 0, None
    can_grace = not self.graced and GRACE_TURNS > 0
    can_extend = self.extends < TURN_EXTEND_ROUNDS and TURN_EXTEND_TURNS > 0
    if not can_grace and not can_extend:
      return 0, None
    left = self.session.time_left()
    if left is not None and left < 10 * 60:
      return 0, None
    report = await self._verify_salvaged()
    self.last_report = report
    self.session.final_message = compose_final(self.session.final_message, report)
    blocking = blocking_issues(report)
    if blocking and can_grace:
      self.graced = True
      await self.session.log(f"budget: {len(blocking)} deliverables missing at turn {turn}; granting {GRACE_TURNS} turns")
      return GRACE_TURNS, GRACE_PROMPT.format(issues="\n".join(f"- {i}" for i in blocking[:10]), extra=GRACE_TURNS)
    if not can_extend:
      return 0, None
    share = (left / self.total_time) if left is not None and self.total_time else None
    open_issues = [i for i in report.issues if not i.startswith(verify.UNSOURCED)]
    if SELF_CHECK and not blocking:
      state, lines, _ = await self._selfcheck()
      if state == "failing":  # the model's own measurement says a hard constraint is not met: worth the extension
        open_issues += [f"self-check `{selfcheck.PATH}`, hard constraint: {l}" for l in lines[:6]]
    floor = TURN_EXTEND_MIN_SHARE if TURN_EXTEND_PROPORTIONAL else TURN_EXTEND_TIME_SHARE
    if not open_issues and (share is None or share < floor):
      return 0, None
    grant = self._extension(turn, left)
    self.extends += 1
    await self.session.log(
        f"budget: extension {self.extends}/{TURN_EXTEND_ROUNDS} at turn {turn}: {grant} turns,"
        f" {len(open_issues)} open finding(s), time left {'n/a' if share is None else f'{share:.0%}'}"
    )
    return grant, EXTEND_PROMPT.format(
        minutes=int(left // 60) if left is not None else "many", extra=grant, n=self.extends,
        max=TURN_EXTEND_ROUNDS, ok=("Checked: " + "; ".join(report.ok[:8]) + ".") if report.ok else "",
        issues=("Problems it found, which the grader would also see:\n" + "\n".join(f"- {i}" for i in open_issues[:12]))
        if open_issues else "It found no problem in the files' shape; the open work is the engineering content.",
    ) + ("\n" + "\n".join(f"[harness: {n}. Check that archive and re-pack it after any change.]" for n in self.assembled[-2:])
         if self.assembled else "")

  def _extension(self, turn: int, left: float | None) -> int:
    """TURN_EXTEND_PROPORTIONAL: the turns that fit in 85 % of the time left at this run's pace so far, between 10
    and TURN_EXTEND_MAX; TURN_EXTEND_TURNS when the pace is unknown or the switch is off."""
    if not TURN_EXTEND_PROPORTIONAL or left is None or not self.total_time or turn <= 0:
      return TURN_EXTEND_TURNS
    used = self.total_time - left
    if used <= 0:
      return TURN_EXTEND_TURNS
    return max(10, min(TURN_EXTEND_MAX, int(0.85 * left / (used / turn))))

  async def _verify_salvaged(self) -> verify.Report:
    """verify(); with ARCHIVE_SALVAGE a missing archive whose members are on disk is packed first; with
    ARCHIVE_REPACK an archive that lacks a member lying on disk, or holds an older copy of one, is packed again."""
    report = await verify.verify(self.session, self.cl)
    if ARCHIVE_SALVAGE and report.issues:
      notes = await verify.assemble_archives(self.session, self.cl, report)
      if notes:
        self.assembled += notes
        report = await verify.verify(self.session, self.cl)
    if ARCHIVE_REPACK:
      notes = await verify.archive_state(self.session, self.cl, report, apply=True)
      if notes:
        self.assembled += notes
        report = await verify.verify(self.session, self.cl)
    self._thin_once(report)
    return report

  def _time_for_review(self) -> bool:
    left = self.session.time_left()
    return left is None or left > 20 * 60

  def final_prompt(self, why: str) -> str:
    return FINAL_PROMPT.format(why=why)

  def after_tools(self, turn: int, left: float | None) -> str:
    notes = []
    if IO_HELPERS and ERROR_STREAK > 0 and self.err_streak >= ERROR_STREAK and turn - self.last_err_hint >= ERROR_STREAK:
      self.last_err_hint = turn
      notes.append(ERROR_STREAK_HINT.format(n=self.err_streak, helper=HELPER_PATH))
    if self.notes_path:
      self.since_notes = 0 if self.touched_notes else self.since_notes + 1
      self.touched_notes = False
      if self.since_notes >= READ_SWEEP_TURNS:
        self.since_notes = 0
        self.notes_nudges += 1
        notes.append(NOTES_NUDGE.format(n=READ_SWEEP_TURNS, notes=self.notes_path))
    if self.cl.deliverables and not self.nudged_draft and turn >= FIRST_DRAFT_TURN:
      self.nudged_draft = True
      notes.append(
          "[harness: by now a first complete version of every deliverable should exist on disk at: "
          + ", ".join(d.path for d in self.cl.deliverables[:6])
          + ". If not, write it next, then keep improving it.]"
          + (f"\n[harness: then run your self-check script so `{selfcheck.PATH}` holds the measured value of every"
             " hard constraint of the brief for these files.]" if SELF_CHECK else "")
      )
    if not self.nudged_wrap and left is not None and left < WRAP_UP_MINUTES * 60:
      self.nudged_wrap = True
      notes.append(
          f"[harness: under {WRAP_UP_MINUTES} minutes left. Make sure every deliverable is written and complete,"
          " then answer without a tool call with your final summary.]"
      )
    return ("\n" + "\n".join(notes)) if notes else ""


def blocking_issues(report: verify.Report) -> list[str]:
  """Findings that mean a deliverable is not there at all: they send the model back to work without using a repair
  round. A member missing from an existing archive is a repair finding; an unchanged starter blocks (STARTER_GATE)."""
  prefixes = ("MISSING", "EMPTY", "CORRUPT") + (("UNCHANGED",) if STARTER_GATE else ())
  return [i for i in report.issues if i.startswith(prefixes) and not i.startswith(verify.IN_ZIP)]


_HARNESS_BLOCK_RE = re.compile(
    r"\n*\s*---\n(?:Harness note: |Files delivered \(opened and parsed by the harness|Known gaps at the end of the run:)"
)


def compose_final(text: str, report: verify.Report | None, failure: str = "", notes: list[str] | None = None) -> str:
  """Model text plus the harness's verified file list (the judge reads both)."""
  text = (text or "").strip()
  cut = _HARNESS_BLOCK_RE.search("\n" + text)
  if cut:  # a block composed earlier in the run (grace turns, an interim verify): keep one, the newest
    text = ("\n" + text)[:cut.start()].strip()
  block = verify.summary_lines(report) if report else ""
  if not text:
    text = "The run ended before the model wrote its summary."
  if failure:
    block = (f"Harness note: the model loop ended without a result: {failure}\n" + block).strip()
  if notes:
    block = ("\n".join(f"Harness note: {n}." for n in notes) + "\n" + block).strip()
  return text + ("\n\n---\n" + block if block else "")


def helper_rules() -> str:
  """The helper's readers in the opening (IO_HELPERS), plus its writers (IO_WRITERS)."""
  text = HELPER_RULES.format(helper=HELPER_PATH, helper_dir=HELPER_PATH.rsplit("/", 1)[0] or "/")
  if IO_WRITERS:
    text += WRITER_RULES.format(helper=HELPER_PATH)
  return text


async def install_helper(session: taskbridge.Session) -> bool:
  """Copies ple_io.py into the task container at HELPER_PATH (IO_HELPERS)."""
  src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ple_io.py")
  try:
    with open(src, "rb") as fh:
      data = fh.read()
    await session.write_file(HELPER_PATH, data)
  except (OSError, taskbridge.TaskError) as exc:
    await session.log(f"helper: could not write {HELPER_PATH}: {exc}")
    return False
  await session.log(f"helper: {HELPER_PATH} written ({len(data)} bytes)")
  return True


def drop_brief_files(cl: checklist_mod.Checklist, files: list[str]) -> int:
  """A brief file that was in the workspace before the run (Task.md, README.md, ...) is an input: the triage quotes
  it under its path, and that path must not be read back as a deliverable."""
  present = set(files)
  keep = [
      d for d in cl.deliverables
      if not (d.path in present and d.path.rsplit("/", 1)[-1].lower() in triage.BRIEF_NAMES)
  ]
  dropped = len(cl.deliverables) - len(keep)
  cl.deliverables = keep
  return dropped


def notes_path_for(cl: checklist_mod.Checklist) -> str:
  """Where the model keeps its notes: next to the brief, never inside a deliverable folder."""
  import posixpath  # pylint: disable=g-import-not-at-top

  base = (cl.base or cl.workdir).rstrip("/") or "/"
  path = posixpath.join(base, NOTES_NAME)
  dirs = [d.path.rstrip("/") for d in cl.deliverables if d.kind == "dir" or d.path.endswith("/")]
  if any(path.startswith(d + "/") for d in dirs):
    path = posixpath.join("/tmp", NOTES_NAME)
  return path


def fit_context(system: str, instruction: str, brief: str, inventory: str, checklist: str,
                budget_tokens: int = CONTEXT_BUDGET_TOKENS) -> tuple[str, str, int]:
  """Trims brief and inventory so the opening turn fits the token budget.

  Returns (brief, inventory, estimated_tokens). Estimate: 4 chars per token
  plus ~700 tokens for the tool schemas and the working rules. The inventory
  gives way first (its tail: summaries, then listing), the brief file second;
  the instruction is never cut. Each cut leaves a note on how to read the rest.
  """
  fixed = len(system) + len(instruction) + len(checklist) + 700 * 4
  room = budget_tokens * 4 - fixed
  if room < 2000:
    room = 2000
  if len(brief) + len(inventory) > room:
    keep_inv = max(1500, room - len(brief))
    if len(inventory) > keep_inv:
      inventory = inventory[:keep_inv] + "\n[... inventory cut to fit the context budget; list and read files with your tools]"
    keep_brief = max(1500, room - len(inventory))
    if len(brief) > keep_brief:
      brief = brief[:keep_brief] + "\n[... brief file cut to fit the context budget: read the file itself for the rest]\n\n"
  tokens = (fixed + len(brief) + len(inventory)) // 4
  return brief, inventory, tokens


async def solve(session: taskbridge.Session) -> str:
  """Entry point called by taskbridge for each task."""
  t0 = time.monotonic()
  print(
      f"task: workdir {session.workdir}, model {engine.MODEL}, {len(session.mcp_servers)} MCP server(s),"
      f" time {session.time_left()}",
      file=sys.stderr, flush=True,
  )
  session.final_message = "The run ended before any summary was written."
  cl = checklist_mod.extract(session.instruction, session.workdir)

  brief, inventory, tooling = "", "", ""
  files: list[str] = []
  listing: list[tuple[int, str]] = []  # (size, path) of every workspace file, for the provenance corpus
  if TRIAGE:
    try:
      inv = await triage.inventory(session, cl)
      brief, inventory = inv["brief"], inv["inventory"]
      tooling = str(inv.get("tooling") or "")
      listing = list(inv.get("files") or [])
      files = [p for _, p in listing]
      if brief:
        # the brief file (task.md) often holds the real deliverable spec
        cl = checklist_mod.extract(session.instruction, session.workdir, brief)
        brief = "## The brief file(s) in the workspace\n" + brief + "\n\n"
    except (taskbridge.TaskError, RuntimeError, ValueError) as exc:
      await session.log(f"triage failed: {exc}")

  how = ""
  if CHECKLIST_LLM:
    text = await engine.one_shot(
        session,
        CHECKLIST_SYSTEM,
        checklist_mod.MODEL_PROMPT
        + "\n\nBRIEF:\n" + session.instruction
        + (("\n\n" + brief) if brief else "")
        + "\n\nREGEX DRAFT (correct it):\n" + cl.to_json(),
        max_tokens=3000,
    )
    added = checklist_mod.merge_model(cl, text) if text else 0
    how = f", refined by the model (+{added})" if text else ""
  verify.CLASH_CHECK = CLASH_CHECK and IFC_GEOM_CHECK and "clash" in (session.instruction + brief).lower()
  verify.SCRIPT_ARGV = "sys.argv" in session.instruction + brief
  if verify.CLASH_CHECK:
    await session.log("verify: clash check on (the brief asks for a clash-free model)")
  dropped = drop_brief_files(cl, files)
  if dropped:
    await session.log(f"checklist: {dropped} brief file(s) of the workspace are inputs, not deliverables")
  await session.log(
      f"checklist: {len(cl.deliverables)} deliverables: " + ", ".join(d.path for d in cl.deliverables)[:1500]
  )
  members = [f"{d.path.rsplit('/', 1)[-1]}: {', '.join(d.members)}" for d in cl.deliverables if d.members]
  if members or cl.constraints:
    await session.log(
        f"checklist: zip members {'; '.join(members)[:600] or 'none'}; {len(cl.constraints)} method rule(s)"
        f" ({cl.constraints_source or 'none'})"
    )
  if VERIFY_TEMPLATE and files:
    paired = checklist_mod.match_templates(cl, files)
    await session.log(
        f"templates: {paired} deliverable(s) paired with a template: "
        + "; ".join(f"{k or d.path.rsplit('/', 1)[-1]} <- {t.rsplit('/', 1)[-1]}" for d in cl.deliverables for k, t in d.templates.items())[:800]
    )
  if STARTER_CHECK:
    try:
      starters = await verify.snapshot_starters(session, cl)
      if starters:
        await session.log(f"starter check: {len(starters)} deliverable(s) exist at start: " + ", ".join(starters)[:600])
      if STARTER_GATE:
        for path in starters:
          d = cl.find(path)
          if d is not None:
            d.notes.insert(0, STARTER_NOTE.format(size=verify.STARTER_SIZES.get(path, 0)))
    except Exception as exc:  # pylint: disable=broad-exception-caught
      await session.log(f"starter check failed: {exc}")
  notes_path = notes_path_for(cl) if NOTES_PHASE else ""

  left = session.time_left()
  system = SYSTEM.format(workdir=session.workdir)
  checklist_text = cl.to_prompt()
  brief, inventory, est_tokens = fit_context(system, session.instruction, brief, inventory, checklist_text)
  context = CONTEXT.format(
      brief=brief,
      how=how,
      checklist=checklist_text,
      inventory=inventory or "(no inventory: the harness could not list the workspace)",
      first_draft=FIRST_DRAFT_TURN,
  )
  if left is not None:
    context += f"\n- Total time for this task: about {int(left // 60)} minutes."
  if PROVENANCE_CHECK:
    context += PROVENANCE_RULE
  if SELF_CHECK:
    context += "\n" + selfcheck.rules()
  if notes_path:
    context += "\n" + NOTES_RULES.format(notes=notes_path, sweep=READ_SWEEP_TURNS)
  if IO_HELPERS and await install_helper(session):
    context += "\n" + helper_rules()
  box = None
  if TOOLBOX_PY:
    box = toolbox.Toolbox(session, toolbox.output_root([d.path for d in cl.deliverables], session.workdir), session.workdir)
    context += "\n" + toolbox.rules(box.root, tooling)
    await session.log(f"toolbox: on, outputs go under {box.root}; libraries: {', '.join(toolbox.libraries())}"[:600])
  oracle_path = next((p for p in files if p.rsplit("/", 1)[-1] == "oracle_client.py"), "") if ORACLE_USE else ""
  if oracle_path:
    context += "\n" + ORACLE_RULE.format(path=oracle_path)
    await session.log(f"oracle: {oracle_path} found; rule on, finish refused while never called")
  opening = [
      {"role": "user", "content": session.instruction},
      {"role": "user", "content": context},
  ]
  hooks = SiteHooks(session, cl, notes_path, listing)
  hooks.oracle = oracle_path
  agent = engine.Agent(session, system, opening, hooks)
  if box:
    agent.use_toolbox(box)
  await session.log(
      f"context: instruction {len(session.instruction)} chars, brief file {len(brief)} chars, inventory"
      f" {len(inventory)} chars, checklist {len(cl.deliverables)} deliverables, about {est_tokens} tokens"
      f" (budget {CONTEXT_BUDGET_TOKENS}); triage+checklist took {time.monotonic() - t0:.0f}s; starting the loop"
  )
  text, failure = "", ""
  try:
    text = await agent.run()
    failure = agent.failure
  except (taskbridge.Cancelled, asyncio.CancelledError):
    if box:
      box.close()
    raise
  except taskbridge.TaskError as exc:
    # the task container stopped answering: nothing more can be written
    failure = f"task container error: {exc}"
    await session.log(f"model loop aborted: {failure}")
  except Exception as exc:  # pylint: disable=broad-exception-caught
    # a harness bug must not turn a run with files on disk into an `error`
    # frame without a summary; the message records it for the log and judge
    failure = f"harness error {type(exc).__name__}: {str(exc)[:300]}"
    await session.log(f"model loop crashed: {failure}")

  report = hooks.last_report
  left = session.time_left()
  if (report is None or report.issues) and (left is None or left > 4) and not failure.startswith("task container"):
    try:
      report = await hooks._verify_salvaged()  # pylint: disable=protected-access
      if PLACEHOLDER_DELIVERABLES and report.issues and (left is None or left > 3):
        why = failure or "the model answered without producing it"
        if await verify.write_placeholders(session, cl, report, why):
          report = await verify.verify(session, cl)
    except (taskbridge.TaskError, taskbridge.Cancelled):
      pass
  if not failure:
    try:
      report = await listpass.run(session, cl, system, session.instruction, brief, report)
    except (taskbridge.TaskError, taskbridge.Cancelled) as exc:
      await session.log(f"register pass: stopped: {exc}")
  if SELF_CHECK and not failure.startswith("task container") and (left is None or left > 4):
    try:
      state, lines, rows = await hooks._selfcheck()  # pylint: disable=protected-access
      await session.log(
          f"selfcheck at the end: {state}, {rows} check(s), {hooks.sc_rounds}/{selfcheck.ROUNDS} round(s) used"
          + (": " + "; ".join(lines)[:400] if lines and state != "ok" else "")
      )
    except (taskbridge.TaskError, taskbridge.Cancelled):
      pass
  if box:
    if box.runs:
      await session.log(f"toolbox: {box.runs} run(s), {len(box.copied)} file(s) copied to the task container")
    box.close()
  final = compose_final(text, report, failure, hooks.assembled)
  session.final_message = final
  await session.log(
      f"done after {time.monotonic() - t0:.0f}s, {agent.turn} turns, {agent.retries} retried calls"
      + (f", {agent.think_exhausted} turn(s) lost to reasoning at the output limit" if agent.think_exhausted else "")
      + (f", loop failure: {failure[:120]}" if failure else "")
  )
  return final
