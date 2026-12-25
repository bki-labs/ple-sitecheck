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

"""Deliverable checklist: what the task wants on disk, parsed from its text.

`extract(instruction, workdir, extra_text)` finds deliverable paths (files and
folders), zip members, spreadsheet sheet/column names and DXF layer names with
regular expressions over generic brief phrasing ("save it as X", "write
`output/...`", "### 1. `file.xlsx`", "sheet `Name`: `col`, `col`").
`merge_model(checklist, json_text)` folds in the model's own reading of the
brief (one cheap call made by `harness.py`). The checklist drives the
verification pass in `verify.py` and the fallback final message.

Only the task text is read here: never a grader, never our own artifacts, and
nothing here is specific to any task.
"""

from __future__ import annotations

import dataclasses
import json
import os
import posixpath
import re

# h9 switches (on by default; "0" gives the h8 behaviour):
# ZIP_MEMBERS: files listed under "X.zip containing" as a plain numbered or bulleted list are members of the zip, and
#   a bare file name next to a zip deliverable is a member too, never a file of its own at the task root.
# CONSTRAINT_ECHO: the brief's method/format rules ("edit X rather than ...", "at the zip root", "numbers not
#   formulas") are kept on the checklist and shown again at every checkpoint.
ZIP_MEMBERS = os.environ.get("ZIP_MEMBERS", "1") == "1"
CONSTRAINT_ECHO = os.environ.get("CONSTRAINT_ECHO", "1") == "1"
MAX_CONSTRAINTS = 8

EXTS = (
    "xlsx|xlsm|csv|tsv|docx|pdf|md|txt|json|yaml|yml|ifc|dxf|dwg|py|zip|pptx|"
    "html|xml|eml|step|stp|svg|png|ics|sql|db"
)
# a file name with one of the extensions, optionally with folders in front,
# possibly absolute; not preceded by a word character, a dot or a hyphen (so
# "2026-10-31.docx" is not cut out of "Memo_2026-10-31.docx")
FILE_RE = re.compile(
    rf"(?<![\w.\-])(/?(?:[\w.\-]+/)*[\w.\-]+\.(?:{EXTS}))(?![\w/])", re.I
)
DIR_TOKEN_RE = re.compile(
    r"\b(?:under|in|into|to|at)\s+`((?:/?[\w.\-]+/)+)`", re.I
)
WORKING_IN_RE = re.compile(r"working (?:directory is|in) `?(/[\w./\-]+?)`?[\s.,;:]")
OUTPUT_VERBS = re.compile(
    r"\b(save|saved|saving|write|written|writing|deliver|deliverables?|output|"
    r"produce|producing|submit|submission|export|create|generate|place|put|"
    r"issue|store|record|named?|file it|hand (?:in|over)|return)\b",
    re.I,
)
INPUT_WORDS = re.compile(
    r"\b(attached|provided|given|read|inputs?|library|templates?|reference|"
    r"example|standards?|records?|are in|is in|located|contains?|cites?|"
    r"from the|listed in|in the (?:folder|directory))\b",
    re.I,
)
OUTPUT_DIR_RE = re.compile(r"(^|/)(output|outputs|submission|deliverables?|out|results?)(/|$)", re.I)
TEMPLATE_RE = re.compile(r"template|example|sample|\boracle", re.I)
HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s+(.*?)\s*$")
TOP_HEADING_RE = re.compile(r"^\s{0,3}#{1,2}\s+(?!\d)")
ITEM_FILE_RE = re.compile(
    rf"^\s*(?:\*\*)?(?:[-*]|\d+[.)])\s*(?:\*\*)?\s*`?([\w.\-]+\.(?:{EXTS}))`?", re.I
)
BULLET_RE = re.compile(r"^\s*(?:[-*]|\d+[.)])\s+")
SHEET_BOLD_RE = re.compile(r"^\s*\*\*([^*`]{1,60})\*\*\s*(?:\([^)]*\))?\s*[:—–-]")
SHEET_TICK_RE = re.compile(r"^\s*`([^`]{1,60})`\s*(?:\([^)]*\))?\s*[:—–-]")
SHEET_NAMED_RE = re.compile(
    r"\b(?:work)?sheets?\s+(?:named\s+|called\s+)?`([^`]+)`", re.I
)
COLUMNS_HINT_RE = re.compile(r"\b(columns?|headers?|fields?|header row)\b", re.I)
TICKS_RE = re.compile(r"`([^`]+)`")
FENCE_RE = re.compile(r"```[a-z]*\n(.*?)```", re.S)
LAYER_RE = re.compile(r"\blayers?\s+`([^`]+)`(?:\s*(?:,|and|or)\s*`([^`]+)`)*", re.I)
IDENT_RE = re.compile(r"^[A-Za-z_][\w .\-/%()]*$")
# ZIP_MEMBERS: "`output/submission.zip` containing", "a zip ... with these files", "package them into ... zip"
ZIP_LEAD_RE = re.compile(
    r"\.zip\b[^\n]{0,160}?\b(contain(?:s|ing)?|consist(?:s|ing)? of|includ(?:es|ing)|holds?|holding|with (?:these|the following))\b",
    re.I,
)
# a list item that opens with a file name ("1. `name.ext`: ...", "- `name.ext` -- ...") or a folder ("1. `folder/`: ...")
LIST_MEMBER_RE = re.compile(
    rf"^\s{{0,6}}(?:[-*+]|\d+[.)])\s+(?:\*\*)?`?((?:[\w.\-]+/)*[\w.\-]+\.(?:{EXTS})|(?:[\w.\-]+/)+)`?(?:\*\*)?(?=\s*(?:[:;,(]|--|[—–-]|$))",
    re.I,
)
INLINE_MEMBER_RE = re.compile(rf"`([\w.\-]+\.(?:{EXTS}))`", re.I)
# "zip them to `x.zip`:", "pack them into one zip"
ZIP_VERB_RE = re.compile(r"\b(?:zip|package|pack|bundle|archive)s?\s+(?:them|these|those|the\s+\w+\s+files|the files)\b[^\n]{0,120}\.zip\b", re.I)
# a table row whose first cell is one file name: "| `name.json` | what it is |"
TABLE_MEMBER_RE = re.compile(rf"^\s*\|\s*`([\w.\-]+\.(?:{EXTS}))`\s*\|", re.I)
DELIVER_CONTEXT_RE = re.compile(r"\b(deliver\w*|write|produce|submit\w*|hand (?:back|in|over)|zip|package|issue)\b", re.I)
INPUT_CONTEXT_RE = re.compile(r"\b(provided|given|inputs?|attached|library|corpus|shipped|you (?:have|receive)|workspace (?:holds|contains))\b", re.I)


@dataclasses.dataclass
class Deliverable:
  """One file (or folder) the task wants, with what we know about its shape."""

  path: str
  kind: str = ""
  members: list[str] = dataclasses.field(default_factory=list)
  # sheet -> columns; for zips `member.xlsx::Sheet`; the sheet "*" means "some
  # sheet must carry these columns"
  sheets: dict[str, list[str]] = dataclasses.field(default_factory=dict)
  layers: list[str] = dataclasses.field(default_factory=list)
  notes: list[str] = dataclasses.field(default_factory=list)
  source: str = "regex"
  token: str = ""
  # template files in the workspace the deliverable is modelled on: "" -> the
  # file itself, "member.ext" -> a zip member (filled by match_templates)
  templates: dict[str, str] = dataclasses.field(default_factory=dict)

  def merge(self, other: "Deliverable") -> None:
    for m in other.members:
      if m not in self.members:
        self.members.append(m)
    for s, cols in other.sheets.items():
      have = self.sheets.setdefault(s, [])
      for c in cols:
        if c not in have:
          have.append(c)
    for l in other.layers:
      if l not in self.layers:
        self.layers.append(l)
    for n in other.notes:
      if n not in self.notes:
        self.notes.append(n)
    if other.source == "model" and self.source == "regex":
      self.source = "regex+model"


@dataclasses.dataclass
class Checklist:
  """Everything `verify.py` checks before the harness lets the model finish."""

  workdir: str
  base: str
  deliverables: list[Deliverable] = dataclasses.field(default_factory=list)
  inputs: list[str] = dataclasses.field(default_factory=list)
  requirements: list[str] = dataclasses.field(default_factory=list)
  early_draft: bool = False
  # CONSTRAINT_ECHO: method/format rules copied from the brief (model call, else the regex in `_constraints`)
  constraints: list[str] = dataclasses.field(default_factory=list)
  constraints_source: str = ""

  def find(self, path: str) -> Deliverable | None:
    for d in self.deliverables:
      if d.path == path:
        return d
    return None

  def add(self, d: Deliverable) -> Deliverable:
    have = self.find(d.path)
    if have:
      have.merge(d)
      return have
    self.deliverables.append(d)
    return d

  def to_prompt(self) -> str:
    """Markdown the model sees: paths, members, sheets/columns, layers."""
    if not self.deliverables:
      return (
          "No deliverable path could be parsed from the brief. Decide the exact"
          " path(s) and format(s) from the brief yourself, state them in your"
          " first message, and write them early."
      )
    lines = []
    for d in self.deliverables:
      lines.append(f"- `{d.path}`" + (f" ({d.kind})" if d.kind else ""))
      if d.members:
        lines.append(
            "  - zip must contain at its root"
            + (" (names as the brief writes them; a name with a placeholder letter stands for one file per item, a"
               " name ending in / is a folder inside the zip)" if ZIP_MEMBERS else "")
            + ": " + ", ".join(f"`{m}`" for m in d.members)
        )
      for s, cols in d.sheets.items():
        label = "a sheet" if s.endswith("*") else f"sheet `{s}`"
        lines.append(f"  - {label}" + (": columns " + ", ".join(f"`{c}`" for c in cols) if cols else ""))
      if d.layers:
        lines.append("  - layers: " + ", ".join(f"`{l}`" for l in d.layers))
      for n in d.notes[:4]:
        lines.append(f"  - {n}")
    if self.requirements:
      lines.append("")
      lines.append("Key requirements to design to (from the brief):")
      lines += [f"- {r}" for r in self.requirements[:25]]
    if self.constraints:
      lines.append("")
      lines.append(self.constraints_block())
    return "\n".join(lines)

  def constraints_block(self) -> str:
    """The brief's method/format rules as a block that is shown again at each checkpoint ("" when there are none)."""
    if not self.constraints:
      return ""
    return "\n".join(
        ["Method and format rules of the brief (quoted; a deliverable that breaks one is not accepted):"]
        + [f"- {c}" for c in self.constraints[:MAX_CONSTRAINTS]]
    )

  def to_json(self) -> str:
    return json.dumps(
        {
            "base": self.base,
            "deliverables": [
                {k: v for k, v in dataclasses.asdict(d).items() if k not in ("token", "templates")}
                for d in self.deliverables
            ],
            "inputs": self.inputs,
        },
        indent=1,
    )


def resolve(path: str, base: str) -> str:
  path = path.strip().strip("`'\"")
  trailing = path.endswith("/")
  if not path.startswith("/"):
    path = posixpath.join(base, path)
  out = posixpath.normpath(path)
  return out + ("/" if trailing and not out.endswith("/") else "")


def _kind(path: str) -> str:
  if path.endswith("/"):
    return "dir"
  name = path.rsplit("/", 1)[-1]
  return name.rsplit(".", 1)[-1].lower() if "." in name else ""


def _sentences(text: str) -> list[str]:
  return [s for s in re.split(r"(?<=[.!?])\s+(?=[A-Z`/#*-])|\n+", text) if s.strip()]


def _score(sentence: str, token: str, pos: int) -> int:
  before = sentence[:pos]
  score = 0
  if OUTPUT_VERBS.search(sentence):
    score += 2
  if OUTPUT_DIR_RE.search(token) or token.lower().startswith("submission"):
    score += 2
  if INPUT_WORDS.search(before) and not OUTPUT_VERBS.search(before):
    score -= 3
  elif INPUT_WORDS.search(sentence) and not OUTPUT_VERBS.search(sentence):
    score -= 2
  if re.search(r"\b(as|to|into|at)\s+`?\**" + re.escape(token), sentence):
    score += 1
  if re.search(r"\b(read|open|see|refer|from|run)\s+`?" + re.escape(token), sentence, re.I):
    score -= 2
  if re.search(r"^\s*[-*]\s*`" + re.escape(token) + r"`\s*:", sentence):
    score -= 2  # "- `file`: what it is" lists an input
  return score


def extract(instruction: str, workdir: str, extra_text: str = "") -> Checklist:
  """Builds the checklist from the instruction (and e.g. task.md's text)."""
  text = instruction + ("\n\n" + extra_text if extra_text else "")
  m = WORKING_IN_RE.search(text + " ")
  base = m.group(1).rstrip("/") if m else workdir
  cl = Checklist(workdir=workdir, base=base)
  cl.early_draft = bool(
      re.search(r"first (?:complete|COMPLETE) version|write .{0,40} early", text)
  )

  # 1. file and folder tokens, sentence by sentence
  for sentence in _sentences(text):
    for mt in FILE_RE.finditer(sentence):
      token = mt.group(1)
      path = resolve(token, base)
      if TEMPLATE_RE.search(token):
        if path not in cl.inputs:
          cl.inputs.append(path)
        continue
      score = _score(sentence, token, mt.start())
      if score >= 2:
        cl.add(Deliverable(path=path, kind=_kind(path), token=token))
      elif score <= -1 and path not in cl.inputs:
        cl.inputs.append(path)
    if OUTPUT_VERBS.search(sentence):
      for dm in DIR_TOKEN_RE.finditer(sentence):
        token = dm.group(1)
        if TEMPLATE_RE.search(token) or INPUT_WORDS.search(sentence[:dm.start()]) and not OUTPUT_VERBS.search(sentence[:dm.start()]):
          continue
        if OUTPUT_DIR_RE.search(token) or re.search(r"\b(save|write|deliver|put|place)\b", sentence, re.I):
          cl.add(Deliverable(path=resolve(token, base), kind="dir", token=token))

  # 2. component files listed as "### 1. `file.ext`" or "**1. `file.ext`**"
  # anywhere in the brief: members of the zip if there is one, else
  # deliverables in the base folder
  members = _members(text)
  zips = [d for d in cl.deliverables if d.kind == "zip"]
  if zips:
    for name in members:
      if name not in zips[0].members:
        zips[0].members.append(name)
    for name, sub in members.items():
      for sheet, cols in sub.sheets.items():
        zips[0].sheets[f"{name}::{sheet}"] = cols
      for layer in sub.layers:
        zips[0].layers.append(f"{name}::{layer}")
    # a member mentioned on its own is not a separate deliverable
    cl.deliverables = [
        d for d in cl.deliverables
        if not (d.kind != "zip" and d.token and "/" not in d.token and d.token in zips[0].members)
    ]
  else:
    for name, sub in members.items():
      d = cl.add(Deliverable(path=resolve(name, base), kind=_kind(name), token=name))
      d.merge(sub)
  if ZIP_MEMBERS:
    zips = [d for d in cl.deliverables if d.kind == "zip"]
    if zips:
      target = _main_zip(zips)
      for name in _listed_members(text):
        if name not in target.members:
          target.members.append(name)
    fold_zip_members(cl)
  if CONSTRAINT_ECHO:
    cl.constraints = _constraints(text)
    cl.constraints_source = "regex" if cl.constraints else ""

  # 3. sheets and layers named for a single workbook / drawing outside a zip
  xlsx = [d for d in cl.deliverables if d.kind in ("xlsx", "xlsm")]
  if len(xlsx) == 1 and not xlsx[0].sheets:
    _sheets_from_text(text, xlsx[0])
  dxfs = [d for d in cl.deliverables if d.kind == "dxf"]
  if len(dxfs) == 1 and not dxfs[0].layers:
    for lm in LAYER_RE.finditer(text):
      for name in TICKS_RE.findall(lm.group(0)):
        if name not in dxfs[0].layers:
          dxfs[0].layers.append(name)

  # a folder deliverable that holds a file deliverable is redundant
  files = [d.path for d in cl.deliverables if d.kind != "dir"]
  cl.deliverables = [
      d for d in cl.deliverables
      if d.kind != "dir" or not any(f.startswith(d.path) for f in files)
  ]
  cl.inputs = [p for p in cl.inputs if not cl.find(p)]
  return cl


def _main_zip(zips: list[Deliverable]) -> Deliverable:
  """The archive the brief gives with a folder (`output/submission.zip`) before one named bare."""
  for d in zips:
    if "/" in d.token or d.source != "regex":
      return d
  return zips[0]


def fold_zip_members(cl: Checklist) -> int:
  """ZIP_MEMBERS: with a zip deliverable on the checklist, a deliverable the brief names bare (`book.xlsx`,
  no folder) is a member of that zip, not a file at the task root; a second archive of the same name is the same
  archive. Paths the brief gives with a folder are left alone. Returns how many deliverables were folded."""
  zips = [d for d in cl.deliverables if d.kind == "zip"]
  if not zips:
    return 0
  target = _main_zip(zips)
  keep, folded = [], 0
  for d in cl.deliverables:
    bare = bool(d.token) and "/" not in d.token.strip("/")
    if d is target or not bare or d.kind == "dir" or TEMPLATE_RE.search(d.token):
      keep.append(d)
      continue
    folded += 1
    if d.kind == "zip":
      if d.token.rsplit("/", 1)[-1] != target.path.rsplit("/", 1)[-1]:
        keep.append(d)
        folded -= 1
      else:
        target.merge(d)
      continue
    name = d.token
    if name not in target.members:
      target.members.append(name)
    for sheet, cols in d.sheets.items():
      have = target.sheets.setdefault(sheet if "::" in sheet else f"{name}::{sheet}", [])
      have += [c for c in cols if c not in have]
    for layer in d.layers:
      key = layer if "::" in layer else f"{name}::{layer}"
      if key not in target.layers:
        target.layers.append(key)
  cl.deliverables = keep
  return folded


def _listed_members(text: str) -> list[str]:
  """ZIP_MEMBERS: member names from a plain list or table under a sentence that says what the zip contains.

  "`output/submission.zip` containing:" followed by "1. `folder/`: ...", "2. `book.xlsx`: ..." or by
  "- `table.csv` -- ..."; files named in the lead sentence itself ("containing `study.xlsx` and the report");
  "Write the files and zip them to `x.zip`:" followed by a table; and a table of files ("| `name.ext` |
  what it is |") under a heading or sentence about what to deliver. A list runs to the next heading; paragraphs
  between items do not end it. Items that open with anything but a file or folder
  name are prose and are skipped. A folder keeps its trailing slash.
  """
  lines = text.splitlines()
  found: list[str] = []

  def take(name: str) -> None:
    if name.startswith("/") or TEMPLATE_RE.search(name) or name.lower().endswith(".zip") or OUTPUT_DIR_RE.search(name):
      return
    if name not in found:
      found.append(name)

  for i, line in enumerate(lines):
    lead = ZIP_LEAD_RE.search(line)
    if lead:
      # the lead sentence may wrap: files named in it, after the "containing" word, up to the first blank line
      tail = [line[lead.end():]]
      for nxt in lines[i + 1:i + 6]:
        if not nxt.strip() or BULLET_RE.match(nxt) or HEADING_RE.match(nxt):
          break
        tail.append(nxt)
      sentence = re.split(r"(?<=[.!?])\s", " ".join(tail))[0]
      for name in INLINE_MEMBER_RE.findall(sentence):
        take(name)
    if lead or ZIP_VERB_RE.search(line):
      for nxt in lines[i + 1:i + 120]:
        if HEADING_RE.match(nxt):
          break
        lm = LIST_MEMBER_RE.match(nxt) or TABLE_MEMBER_RE.match(nxt)
        if lm:
          take(lm.group(1))
        elif nxt[:1].strip() and not BULLET_RE.match(nxt) and not nxt.startswith("|") and INPUT_CONTEXT_RE.search(nxt) \
            and not DELIVER_CONTEXT_RE.search(nxt):
          break  # a paragraph about what is given: a list after it names inputs
    tm = TABLE_MEMBER_RE.match(line)
    if tm and tm.group(1) not in found:
      # a table of files: its heading (or the sentence in front of it) must be about what to deliver
      context, heading = [], ""
      for prev in reversed(lines[max(0, i - 40):i]):
        if prev.lstrip().startswith("|"):
          continue
        if HEADING_RE.match(prev):
          heading = prev
          break
        if prev.strip() and len(context) < 6:
          context.append(prev)
      about = " ".join(context[:3] + [heading])
      if DELIVER_CONTEXT_RE.search(about) and not INPUT_CONTEXT_RE.search(heading + " " + " ".join(context[:1])):
        take(tm.group(1))
  return found


STRONG_RULE_RE = re.compile(
    r"\b(rather than|must not|not treated as|(?:is|are) not read|no enclosing|at the (?:zip |archive )?root|at the top level|"
    r"(?:not|must be) formulas?|do not reproduce|never accepted|scores? (?:zero|0)\b)", re.I
)


def _constraints(text: str, limit: int = 6) -> list[str]:
  """CONSTRAINT_ECHO fallback without the model: sentences of the brief that state a method or format rule
  ("edit X rather than writing from scratch", "at the zip root", "must not ..."), whole, in the brief's order."""
  out: list[str] = []
  for para in re.split(r"\n\s*\n", text):
    rows = [l.strip() for l in para.splitlines() if l.strip()]
    if not rows or rows[0].startswith(("#", "|", "```", "    ")) or sum(r.startswith("|") for r in rows) > 1:
      continue
    # list items of one paragraph are separate statements; wrapped lines belong to the item above
    items: list[str] = []
    for raw, row in zip([l for l in para.splitlines() if l.strip()], rows):
      if BULLET_RE.match(raw) or not items:
        items.append(BULLET_RE.sub("", row, count=1))
      else:
        items[-1] += " " + row
    for item in items:
      for sentence in re.split(r"(?<=[.!?])\s+(?=[A-Z`*(])", item):
        s = sentence.strip()
        if not 40 <= len(s) <= 320 or not STRONG_RULE_RE.search(s) or re.match(r"(?i)you are (?:working|the)\b", s):
          continue
        if s not in out:
          out.append(s)
  return out[:limit]


def _blocks(lines: list[str], start: int) -> list[str]:
  """Bullets (with their indented continuation lines) after `start`, until the
  next heading or blank-line-separated paragraph that is not a bullet."""
  out: list[str] = []
  for line in lines[start:]:
    if HEADING_RE.match(line):
      break
    if BULLET_RE.match(line):
      out.append(line.strip())
    elif out and line.startswith((" ", "\t")) and line.strip():
      out[-1] += " " + line.strip()
    elif line.strip() and not out:
      out.append(line.strip())
    elif line.strip() and out and not BULLET_RE.match(line):
      out.append(line.strip())
  return out


def _members(text: str) -> dict[str, Deliverable]:
  """Component files named as numbered headings or bold numbered items."""
  lines = text.splitlines()
  found: dict[str, Deliverable] = {}
  for i, line in enumerate(lines):
    hm = HEADING_RE.match(line)
    name = None
    if hm and re.match(r"^\s*\d+[.)]", hm.group(1)):
      fm = FILE_RE.search(hm.group(1))
      name = fm.group(1) if fm else None
    elif re.match(r"^\s*\*\*\s*\d+[.)]", line):
      im = ITEM_FILE_RE.match(line)
      name = im.group(1) if im else None
    if not name or "/" in name or TEMPLATE_RE.search(name):
      continue
    d = found.setdefault(name, Deliverable(path=name, kind=_kind(name), token=name))
    body = []
    for nxt in lines[i + 1:i + 80]:
      if TOP_HEADING_RE.match(nxt) or re.match(r"^\s{0,3}#{1,6}\s+\d+[.)]", nxt) or re.match(r"^\s*\*\*\s*\d+[.)]", nxt):
        break  # the next section or the next component file
      body.append(nxt)
    section = "\n".join(body)
    if d.kind in ("xlsx", "xlsm"):
      _sheets_from_section(section, d)
    if d.kind in ("csv", "tsv") and not d.sheets:
      _columns_from_fence(section, d)
    if d.kind == "dxf":
      for lm in LAYER_RE.finditer(section):
        for lname in TICKS_RE.findall(lm.group(0)):
          if lname not in d.layers:
            d.layers.append(lname)
  return found


def _column_groups(rest: str) -> list[str]:
  """Backticked groups that form one list: consecutive, separated only by
  commas/"and"/"or"/"/" (so "`tiedown` `yes` or `no`" stops after the list)."""
  groups: list[str] = []
  last_end = None
  for m in TICKS_RE.finditer(rest):
    if last_end is not None:
      sep = rest[last_end:m.start()].strip().lower()
      if sep not in ("", ",", ", and", "and", "or", ", or", ";", "/"):
        break
      if sep in ("or", ", or") and groups and "," not in groups[-1]:
        break  # "`a` or `b`" is a value choice, not a column list
    groups.append(m.group(1))
    last_end = m.end()
  return groups


def _split_cols(groups: list[str]) -> list[str]:
  cols: list[str] = []
  for g in groups:
    parts = [p.strip() for p in g.split(",")] if "," in g else [g.strip()]
    for p in parts:
      if p and IDENT_RE.match(p) and " " not in p.strip() and p not in cols:
        cols.append(p)
  return cols


def _sheets_from_section(section: str, d: Deliverable) -> None:
  """Reads "**Sheet**: `a`, `b`" and "`Sheet`: ... `a, b, c`" bullets."""
  blocks = _blocks(section.splitlines(), 0)
  for block in blocks:
    block = BULLET_RE.sub("", block, count=1)
    sm = SHEET_BOLD_RE.match(block) or SHEET_TICK_RE.match(block)
    if sm:
      sheet = sm.group(1).strip()
      rest = block[sm.end():]
      groups = _column_groups(rest)
      if len(groups) == 1 and "," not in groups[0]:
        # "`Sheet`: one row per X — `a, b, c`": the list comes later
        groups = [g for g in TICKS_RE.findall(rest) if "," in g][:1] or groups
      cols = _split_cols(groups)
      if (" " in sheet and len(sheet.split()) > 3) or not cols:
        # a prose bullet, not a sheet spec
        if not cols:
          continue
      d.sheets.setdefault(sheet, [])
      for c in cols:
        if c not in d.sheets[sheet] and c != sheet:
          d.sheets[sheet].append(c)
      continue
    for sn in SHEET_NAMED_RE.finditer(block):
      d.sheets.setdefault(sn.group(1), [])
      tail = block[sn.end():sn.end() + 300]
      if COLUMNS_HINT_RE.search(tail):
        for c in _split_cols(TICKS_RE.findall(tail)):
          if c not in d.sheets[sn.group(1)]:
            d.sheets[sn.group(1)].append(c)
  # "header row carries exactly these columns:" followed by a code fence
  if not d.sheets:
    _columns_from_fence(section, d)


FENCED_COLUMNS_RE = re.compile(
    r"(columns?|headers?)[^\n]{0,80}(?:\n[^\n]{1,80})?:\s*\n+```[a-z]*\n(.*?)```", re.S | re.I
)


def _columns_from_fence(section: str, d: Deliverable) -> None:
  """ "... columns, exactly these names:" followed by a code fence: the header some sheet (or the CSV) must carry."""
  for hm in FENCED_COLUMNS_RE.finditer(section):
    cols = _split_cols([hm.group(2).replace("\n", " ")])
    if len(cols) >= 2:
      d.sheets["*"] = cols
      break


def _sheets_from_text(text: str, d: Deliverable) -> None:
  for sn in SHEET_NAMED_RE.finditer(text):
    d.sheets.setdefault(sn.group(1), [])
    tail = text[sn.end():sn.end() + 300].split("\n\n")[0]
    if COLUMNS_HINT_RE.search(tail):
      for c in _split_cols(TICKS_RE.findall(tail)):
        if c not in d.sheets[sn.group(1)]:
          d.sheets[sn.group(1)].append(c)


TEMPLATE_WORDS_RE = re.compile(r"(template|example|sample|blank|form|empty|skeleton)s?", re.I)
TEMPLATE_DIR_RE = re.compile(r"(^|/)(templates?|forms?|examples?|samples?)(/|$)", re.I)
TEMPLATE_EXTS = ("xlsx", "xlsm", "docx", "dxf", "csv", "md", "txt", "json")


def _stem(name: str) -> str:
  """A comparable stem: lower-case, no extension, no template words, alnum only."""
  base = name.rsplit("/", 1)[-1]
  if "." in base:
    base = base.rsplit(".", 1)[0]
  base = TEMPLATE_WORDS_RE.sub("", base)
  return re.sub(r"[^a-z0-9]+", "", base.lower())


def match_templates(cl: Checklist, files: list[str]) -> int:
  """Pairs each deliverable (or zip member) with a template of the same format
  found in the workspace: a file whose name or folder says template/example/
  sample/blank/form. Same stem wins; else the only template of that format;
  else the closest stem (difflib, at least 0.6). Returns how many were paired.
  """
  import difflib  # pylint: disable=g-import-not-at-top

  taken = {d.path for d in cl.deliverables}
  candidates = [
      p for p in files
      if p not in taken and _kind(p) in TEMPLATE_EXTS
      and (TEMPLATE_WORDS_RE.search(p.rsplit("/", 1)[-1]) or TEMPLATE_DIR_RE.search(p))
  ]
  if not candidates:
    return 0
  paired = 0
  for d in cl.deliverables:
    targets = [(d.path, "")] if d.kind != "zip" else [(m, m) for m in d.members]
    for name, key in targets:
      ext = _kind(name)
      same = [p for p in candidates if _kind(p) == ext]
      if not same or ext not in TEMPLATE_EXTS:
        continue
      stem = _stem(name)
      score, best = max(
          (
              (1.0 if _stem(p) == stem else difflib.SequenceMatcher(None, stem, _stem(p)).ratio(), p)
              for p in same
          ),
          key=lambda t: t[0],
      )
      if score >= 0.6 or len(same) == 1:
        d.templates[key] = best
        paired += 1
  return paired


MODEL_PROMPT = """You are the checklist extraction step of an engineering-task harness. Read the brief below and \
return ONLY a JSON object (no prose, no code fence) of this shape:
{"deliverables": [{"path": "<exact path as the brief gives it>", "format": "<xlsx|docx|ifc|dxf|csv|json|md|zip|pdf|py|dir|...>", \
"members": ["<file names required inside a zip, at its root>"], "sheets": {"<sheet name>": ["<column header>", ...]}, \
"layers": ["<DXF layer names>"], "notes": ["<short must-have facts: sections, rows, naming, units, date, signatory>"]}],
 "inputs": ["<paths of files the brief gives you to read>"],
 "key_requirements": ["<each hard requirement, limit or rule the result is checked against, with its number and unit>", ...],
 "method_constraints": ["<up to 8 sentences copied VERBATIM from the brief that say HOW a deliverable must or must not be \
made, formatted or packed: e.g. edit the given document rather than write a new one, values not formulas, files at the \
zip root with no enclosing folder, required stages or sections, a register row for every governing requirement>", ...],
 "graded_by": "<programmatic checks|rubric judge|both|unknown>"}
Rules: copy paths and names exactly as written (case, underscores, extension). A path relative to the working directory \
stays relative. A folder the brief says to save files under is a deliverable with format "dir" and a trailing slash. \
Templates, examples, libraries and records you must READ are inputs, not deliverables. Files inside a zip are members \
of the zip, not separate deliverables: list them in the zip's "members" under the name the brief gives (a folder \
inside the zip as `name/`), never as a path of their own. Keep key_requirements to the 25 most consequential items."""


def merge_model(cl: Checklist, json_text: str) -> int:
  """Folds the model's JSON into `cl`. Returns how many deliverables it added."""
  text = json_text.strip()
  text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.S)
  start, end = text.find("{"), text.rfind("}")
  if start < 0 or end < 0:
    return 0
  try:
    data = json.loads(text[start:end + 1])
  except ValueError:
    return 0
  added = 0
  model_paths = set()
  for item in data.get("deliverables") or []:
    if not isinstance(item, dict) or not isinstance(item.get("path"), str) or not item["path"].strip():
      continue
    raw = item["path"].strip()
    fmt = str(item.get("format") or "").lower()
    if fmt == "dir" and not raw.endswith("/"):
      raw += "/"
    path = resolve(raw, cl.base)
    model_paths.add(path)
    d = Deliverable(
        path=path,
        kind=_kind(path) or fmt,
        members=[m for m in item.get("members") or [] if isinstance(m, str)],
        sheets={
            str(k): [str(c) for c in v if isinstance(c, (str, int, float))]
            for k, v in (item.get("sheets") or {}).items()
            if isinstance(v, list)
        } if isinstance(item.get("sheets"), dict) else {},
        layers=[l for l in item.get("layers") or [] if isinstance(l, str)],
        notes=[n for n in item.get("notes") or [] if isinstance(n, str)][:6],
        source="model",
        token=item["path"].strip().strip("`'\"") if ZIP_MEMBERS else "",
    )
    if cl.find(path) is None:
      added += 1
    cl.add(d)
  inputs = {resolve(p, cl.base) for p in data.get("inputs") or [] if isinstance(p, str) and p.strip()}
  cl.deliverables = [
      d for d in cl.deliverables
      if not (d.source == "regex" and d.path in inputs and d.path not in model_paths)
  ]
  for p in inputs:
    if p not in cl.inputs and cl.find(p) is None:
      cl.inputs.append(p)
  for r in data.get("key_requirements") or []:
    if isinstance(r, str) and r not in cl.requirements:
      cl.requirements.append(r.strip()[:300])
  graded = str(data.get("graded_by") or "")
  if graded and graded != "unknown":
    cl.requirements.insert(0, f"Graded by: {graded}")
  if ZIP_MEMBERS:
    added -= fold_zip_members(cl)
    for d in cl.deliverables:
      if d.kind == "zip":
        # a member the model gave with the archive's own folder in front, or the archive itself, is not a member
        d.members = [m for m in dict.fromkeys(x.strip().strip("`") for x in d.members) if m and not m.lower().endswith(".zip")]
  if CONSTRAINT_ECHO:
    quoted = [
        " ".join(c.split())[:320] for c in data.get("method_constraints") or [] if isinstance(c, str) and len(c.strip()) >= 15
    ]
    if quoted:
      cl.constraints = list(dict.fromkeys(quoted))[:MAX_CONSTRAINTS]
      cl.constraints_source = "model"
  return max(added, 0)
