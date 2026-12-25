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

"""Deliverable verification: exists, non-empty, parses, has the asked shape.

Runs in the serve container on bytes read over the protocol, so it costs no
model tokens. Findings go back to the model as plain text; `ok` lines go into
the final message so the judge sees what was delivered and checked.
"""

from __future__ import annotations

import dataclasses
import io
import os
import shlex
import posixpath
import re
import zipfile
from typing import Any

import parsers
import taskbridge

MIN_TEXT_CHARS = 300
MIN_DOC_CHARS = 400
# h9 THIN_CHECK (set by the harness): a document that parses but is far too small to be the finished deliverable is
# reported as THIN (advice to expand it, never a blocker): Word/PDF text under THIN_DOC_CHARS, md/txt under
# THIN_TEXT_CHARS characters.
THIN_CHECK = False
THIN_DOC_CHARS = 1500
THIN_TEXT_CHARS = 800
THIN = "THIN"
# what the draft gate (harness.py) counts as "not delivered yet"
NOT_DELIVERED = ("MISSING", "EMPTY", "CORRUPT", "UNCHANGED", "PLACEHOLDER", "STALE")
IN_ZIP = "MISSING in zip"


def not_delivered(report: "Report") -> list[str]:
  """The findings that mean a deliverable (or a zip member) is not on disk as the model's own work."""
  return [i for i in report.issues if i.startswith(NOT_DELIVERED)]

# A deliverable the model never produced is replaced, at the very end of a
# failed run, by a file that says so. It carries no engineering content (no
# values, no sheet names, no layers from the brief), so it answers nothing
# and cannot be mistaken for a result: it only makes the failure visible in
# the deliverable the grader opens. Rules: kit docs/rules.md "Deliverables
# already written in the task container before the failure are still graded"
# and "Do not hard-code task answers"; docs/artifacts.md lists "Nothing to
# grade (no deliverable file and no non-empty final_message.md)" as a task
# scored 0, the same as a placeholder, so this changes no score; it leaves a
# traceable record in the deliverable and the final message instead of
# silence. Formats the placeholder is written in: text-like files, docx,
# xlsx, pdf, zip. CAD/BIM/code formats get none (a fake model is noise).
MARKER = "PLE-SITECHECK PLACEHOLDER"
PLACEHOLDER_NOTE = (
    f"{MARKER}: this deliverable was NOT produced. The harness wrote this file at the end of the run because the"
    " model never created it ({reason}). It contains no engineering content, no results and no assumptions; treat"
    " the deliverable as missing."
)
TEXT_LIKE = ("md", "txt", "csv", "tsv", "json", "yaml", "yml", "html", "xml", "rst", "")


@dataclasses.dataclass
class Report:
  issues: list[str]
  ok: list[str]
  # (label, parsed info) of every deliverable (and zip member) that parsed,
  # for the substance report (FINISH_GATE)
  infos: list[tuple[str, dict[str, Any]]] = dataclasses.field(default_factory=list)
  # designation-like strings found in tabular deliverables: token -> where
  # (PROVENANCE_CHECK)
  tokens: dict[str, dict[str, Any]] = dataclasses.field(default_factory=dict)
  # (label, sheet, rows) of every tabular deliverable, header row first
  # (VALUE_CHECK, READBACK)
  tables: list[tuple[str, str, list[list[Any]]]] = dataclasses.field(default_factory=list)

  @property
  def passed(self) -> bool:
    return not self.issues


# STARTER_CHECK: hashes of deliverables that already existed when the run
# started (a starter/template file the task ships at the output path). A
# deliverable still byte-identical to its starter is reported as UNCHANGED,
# so the harness does not take the task's own placeholder for finished work.
# Filled by snapshot_starters(); empty when the check is off.
STARTERS: dict[str, str] = {}
STARTER_SIZES: dict[str, int] = {}


async def snapshot_starters(session: taskbridge.Session, cl: Any) -> list[str]:
  """Records the sha256 of every file deliverable that exists at the start."""
  import base64, hashlib  # pylint: disable=g-import-not-at-top,multiple-imports
  found = []
  for d in cl.deliverables:
    if d.kind == "dir" or d.path.endswith("/"):
      continue
    STARTERS.pop(d.path, None)  # a hash left by an earlier task of this process
    STARTER_SIZES.pop(d.path, None)
    try:
      result = await session.read_result(d.path)
    except taskbridge.TaskError:
      continue
    if not result.get("ok") or result.get("truncated") or not int(result.get("size") or 0):
      continue
    STARTERS[d.path] = hashlib.sha256(base64.b64decode(result.get("content_b64") or "")).hexdigest()
    STARTER_SIZES[d.path] = int(result.get("size") or 0)
    found.append(d.path)
  return found


# IFC_GEOM_CHECK: an IFC deliverable is also opened from disk, validated against its schema (attribute order, types,
# required attributes, GlobalIds: what hand-typed STEP text gets wrong) and its solids are extracted with the geometry
# kernel, all in a child process (a kernel crash must not take the harness down). Set by the harness.
IFC_GEOM = False
IFC_GEOM_PRODUCTS = int(os.environ.get("IFC_GEOM_PRODUCTS", "150"))
IFC_GEOM_SECONDS = int(os.environ.get("IFC_GEOM_SECONDS", "40"))
# CLASH_CHECK: when the brief asks for a clash-free model, solids whose bounding boxes overlap by more than
# CLASH_TOL_M on every axis are reported (axis-aligned runs, racks and columns: the box is the solid). For a
# script deliverable the model.ifc next to it is checked. Set by the harness.
CLASH_CHECK = False
CLASH_TOL_M = float(os.environ.get("CLASH_TOL_M", "0.002"))
SCRIPT_RUN_SECONDS = int(os.environ.get("SCRIPT_RUN_SECONDS", "300"))
SCRIPT_SCRATCH = "/tmp/sitecheck_run"
# The brief says the script writes to sys.argv[1]. Set by the harness.
SCRIPT_ARGV = False
CLASH = "CLASH"
GEOMETRY = "GEOMETRY"
SCHEMA = "SCHEMA"
_GEOM_MARK = "IFC-GEOM-RESULT "
_GEOM_SCRIPT = r"""
import json, sys, time
out = {"opened": False}
try:
    import ifcopenshell, ifcopenshell.geom
    f = ifcopenshell.open(sys.argv[1])
    out["opened"] = True
    limit, budget = int(sys.argv[2]), float(sys.argv[3])
    products = f.by_type("IfcProduct")
    shaped = [p for p in products if getattr(p, "Representation", None)]
    out.update(products=len(products), shaped=len(shaped), tried=0, failed=0, errors=[], invalid=0, violations=[])
    try:
        import ifcopenshell.validate
        log = ifcopenshell.validate.json_logger()
        try:  # EXPRESS WHERE rules (what the graders check) need pytest inside ifcopenshell; schema-only without it
            ifcopenshell.validate.validate(f, log, express_rules=True)
        except ImportError:
            log = ifcopenshell.validate.json_logger()
            ifcopenshell.validate.validate(f, log, express_rules=False)
        texts = [" ".join(str(s.get("message") or "").split()) for s in log.statements]
        out["invalid"] = len(texts)
        texts.sort(key=lambda t: "IfcGloballyUniqueId" in t)  # structural violations before id format ones
        out["violations"] = [t[:260] for t in texts[:4]]
    except Exception as exc:
        out["validate_error"] = f"{type(exc).__name__}: {str(exc)[:200]}"
    step = max(1, len(shaped) // max(limit, 1))
    settings = ifcopenshell.geom.settings()
    t0 = time.time()
    for p in shaped[::step][:limit]:
        if time.time() - t0 > budget:
            out["stopped"] = True
            break
        out["tried"] += 1
        try:
            shape = ifcopenshell.geom.create_shape(settings, p)
            if not len(shape.geometry.verts):
                raise ValueError("the shape has no vertices")
        except Exception as exc:
            out["failed"] += 1
            if len(out["errors"]) < 3:
                out["errors"].append(f"#{p.id()} {p.is_a()}: {type(exc).__name__}: {str(exc)[:140]}")
    if len(sys.argv) > 4 and float(sys.argv[4]) > 0:
        import numpy as np
        tol = float(sys.argv[4])
        skip = ("IfcSpace", "IfcSite", "IfcBuilding", "IfcBuildingStorey", "IfcOpeningElement", "IfcVirtualElement",
                "IfcAnnotation", "IfcGrid", "IfcSpatialZone", "IfcExternalSpatialElement")
        ws = ifcopenshell.geom.settings()
        ws.set("use-world-coords", True)
        it = ifcopenshell.geom.iterator(ws, f, include=[p for p in shaped if p.is_a() not in skip])
        boxes = []
        if it.initialize():
            while time.time() - t0 < 2 * budget:
                sh = it.get()
                v = np.array(sh.geometry.verts).reshape(-1, 3)
                if len(v):
                    boxes.append((f.by_id(sh.id), v.min(0), v.max(0)))
                if not it.next():
                    break
            else:
                out["clash_stopped"] = True
        lo = np.array([b[1] for b in boxes]).reshape(-1, 3)
        hi = np.array([b[2] for b in boxes]).reshape(-1, 3)
        order = np.argsort(lo[:, 0]) if len(boxes) else []
        pairs, floor = [], 0
        for k, i in enumerate(order):
            for j in order[k + 1:]:
                if lo[j, 0] >= hi[i, 0] - tol:
                    break
                ov = np.minimum(hi[i], hi[j]) - np.maximum(lo[i], lo[j])
                if (ov > tol).all():
                    kinds = [boxes[i][0].is_a(), boxes[j][0].is_a()]
                    if kinds.count("IfcCovering") == 1:  # a service rising through a floor or ceiling finish
                        floor += 1
                    else:
                        pairs.append((float(ov.min()), i, j))
        pairs.sort(reverse=True)
        def name(e):
            return f"{e.is_a()} '{getattr(e, 'Name', None) or e.GlobalId}'"
        out["solids"] = len(boxes)
        out["clashes"] = len(pairs)
        out["through_covering"] = floor
        from collections import Counter
        out["clash_kinds"] = [f"{a} x {b}: {n}" for (a, b), n in Counter(
            tuple(sorted((boxes[i][0].is_a(), boxes[j][0].is_a()))) for _, i, j in pairs).most_common(6)]
        out["clash_examples"] = [f"{name(boxes[i][0])} x {name(boxes[j][0])} ({ov * 1000:.0f} mm)" for ov, i, j in pairs[:6]]
except Exception as exc:
    out["error"] = f"{type(exc).__name__}: {str(exc)[:300]}"
print("IFC-GEOM-RESULT " + json.dumps(out))
"""


async def ifc_geometry(data: bytes, clash: bool = False) -> dict[str, Any]:
  """Opens IFC bytes from a file and extracts solids of up to IFC_GEOM_PRODUCTS products, in a child process.

  Returns the child's counts (`opened`, `products`, `shaped`, `tried`, `failed`, `errors`, `error`), or
  `{"skipped": why}` when the check itself did not finish (time limit, kernel crash): that is not a finding.
  """
  import json  # pylint: disable=g-import-not-at-top
  import shutil  # pylint: disable=g-import-not-at-top
  import sys  # pylint: disable=g-import-not-at-top
  import tempfile  # pylint: disable=g-import-not-at-top

  import toolbox  # pylint: disable=g-import-not-at-top

  folder = tempfile.mkdtemp(prefix="ifcgeom_")
  try:
    path = os.path.join(folder, "model.ifc")
    with open(path, "wb") as fh:
      fh.write(data)
    code, timed_out, text = await toolbox.execute(
        [sys.executable, "-B", "-c", _GEOM_SCRIPT, path, str(IFC_GEOM_PRODUCTS), str(IFC_GEOM_SECONDS),
         str(CLASH_TOL_M if clash else 0)],
        folder, 3 * IFC_GEOM_SECONDS + 30,
    )
  except OSError as exc:
    return {"skipped": f"could not start: {exc}"}
  finally:
    shutil.rmtree(folder, ignore_errors=True)
  for line in reversed(text.splitlines()):
    if line.startswith(_GEOM_MARK):
      try:
        return json.loads(line[len(_GEOM_MARK):])
      except ValueError:
        break
  return {"skipped": "time limit" if timed_out else f"the check ended with exit code {code}: {text[-200:]}"}


def geometry_findings(path: str, res: dict[str, Any]) -> tuple[list[str], str]:
  """(issues, ok line) for one IFC deliverable from ifc_geometry()'s result."""
  if res.get("skipped"):
    return [], ""
  if not res.get("opened"):
    return [
        f"CORRUPT: {path} does not open with ifcopenshell.open() ({res.get('error')}); write the model with"
        " ifcopenshell, not as hand-typed STEP text, and open it again before you finish"
    ], ""
  if res.get("error"):
    return [], ""
  products, shaped = int(res.get("products") or 0), int(res.get("shaped") or 0)
  tried, failed = int(res.get("tried") or 0), int(res.get("failed") or 0)
  found = []
  if res.get("clashes"):
    found.append(
        f"{CLASH}: {path}: {res['clashes']} pair(s) of solids overlap by more than {CLASH_TOL_M * 1000:.0f} mm (world"
        f" bounding boxes of {res.get('solids')} solids). By kind: " + "; ".join(res.get("clash_kinds") or [])
        + ". Largest: " + "; ".join(res.get("clash_examples") or [])
        + ". The brief requires zero hard clashes: one is enough to score the model zero. Move or reroute those"
        " elements (change elevation, offset around columns, stop a segment short of the next one instead of"
        " overlapping at joints), rebuild the model and check again until this count is 0"
    )
  if res.get("invalid"):
    found.append(
        f"{SCHEMA}: {path}: ifcopenshell.validate reports {res['invalid']} violation(s) of the IFC schema (attributes in"
        " the wrong position or of the wrong type, a required attribute left empty, an invalid GlobalId), for example: "
        + " | ".join(res.get("violations") or [])
        + ". A grader that reads these entities raises an error and scores the file zero. Create every entity through"
        " ifcopenshell (file.create_entity(...) with named attributes, ifcopenshell.guid.new() for GlobalIds) instead of"
        " typing STEP lines, then run `import ifcopenshell.validate as v; log = v.json_logger(); v.validate(f, log);"
        " print(len(log.statements))` until it prints 0"
    )
  if products and not shaped:
    return found + [
        f"{GEOMETRY}: {path}: none of its {products} IfcProduct entities carries a shape (Representation is empty), so a"
        " grader that extracts geometry finds nothing. Give each element a body (profile + extrusion, placement) with"
        " ifcopenshell and check it with ifcopenshell.geom.create_shape()"
    ], ""
  if failed:
    return found + [
        f"{GEOMETRY}: {path}: the geometry kernel (ifcopenshell.geom.create_shape) fails on {failed} of the {tried}"
        f" products tried ({shaped} of {products} carry a shape): " + "; ".join(res.get("errors") or [])
        + ". A grader that extracts solids rejects such a file whatever its content. Rebuild those elements with"
        " ifcopenshell (closed 2D profile, extrusion depth > 0, placement) and run create_shape() on every product"
    ], ""
  if found:
    return found, ""
  return [], f"{path}: passes IFC schema validation; geometry extracted for {tried} of {shaped} shaped products"


# SELF_CHECK: the format gate (selfcheck.format_finding): a data deliverable that holds a script, or does not start
# as its format does, is CORRUPT whatever a lenient parser makes of it. Set by the harness.
FORMAT_GATE = False

# DXF_LAYER_CHECK (variant D): a required drawing layer counts when entities
# sit on it, not when its name is in the layer table. Set by the harness.
LAYER_ENTITIES = False


def placeholder_bytes(path: str, reason: str) -> bytes | None:
  """The honest placeholder for `path`'s format, or None for formats without one."""
  note = PLACEHOLDER_NOTE.format(reason=reason[:300])
  ext = parsers.ext_of(path)
  if ext in TEXT_LIKE:
    if ext == "json":
      import json  # pylint: disable=g-import-not-at-top
      return json.dumps({"placeholder": True, "note": note}, indent=1).encode()
    return (note + "\n").encode()
  if ext == "docx":
    import docx  # pylint: disable=g-import-not-at-top
    d = docx.Document()
    d.add_paragraph(note)
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()
  if ext in ("xlsx", "xlsm"):
    import openpyxl  # pylint: disable=g-import-not-at-top
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "PLACEHOLDER"
    ws.append([note])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
  if ext == "pdf":
    import pymupdf  # pylint: disable=g-import-not-at-top
    doc = pymupdf.open()
    page = doc.new_page()
    y = 72
    for line in _wrap(note, 90):
      page.insert_text((72, y), line, fontsize=10)
      y += 14
    return doc.tobytes()
  if ext == "zip":
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
      zf.writestr("PLACEHOLDER_README.txt", note + "\n")
    return buf.getvalue()
  return None


def _wrap(text: str, width: int) -> list[str]:
  words, lines, cur = text.split(), [], ""
  for w in words:
    if len(cur) + len(w) + 1 > width:
      lines.append(cur)
      cur = w
    else:
      cur = (cur + " " + w).strip()
  if cur:
    lines.append(cur)
  return lines


async def write_placeholders(session: taskbridge.Session, cl: Any, report: Report, reason: str) -> list[str]:
  """Writes a placeholder for every MISSING/EMPTY file deliverable; returns the paths written."""
  written = []
  for d in cl.deliverables:
    if d.kind == "dir" or d.path.endswith("/"):
      continue
    if not any(i.startswith(("MISSING: " + d.path, "EMPTY: " + d.path)) for i in report.issues):
      continue
    data = placeholder_bytes(d.path, reason)
    if data is None:
      continue
    try:
      # never over an existing non-empty file: re-check right before writing
      res = await session.read_result(d.path)
      if res.get("ok") and int(res.get("size") or 0) > 0:
        continue
      await session.write_file(d.path, data)
      written.append(d.path)
    except (taskbridge.TaskError, taskbridge.Cancelled):
      break
  if written:
    await session.log(f"placeholder deliverables written (no content): {written}")
  return written


# ARCHIVE_SALVAGE: the packing step done by the harness when the model wrote the component files and never built the
# archive (or built it somewhere else). Runs inside the task container; knows only the archive path and the member
# names the brief lists. A real archive already at the path is never touched.
_ASSEMBLE_SCRIPT = r"""
import json, os, sys, zipfile
spec = json.loads(sys.argv[1])
target, members, roots = spec["path"], spec["members"], spec["roots"]
out = {"packed": {}, "missing": [], "skipped": ""}
if os.path.isfile(target) and os.path.getsize(target) > 0:
    try:
        names = zipfile.ZipFile(target).namelist()
    except Exception:
        names = []
    if names and "PLACEHOLDER_README.txt" not in names:
        out["skipped"] = "a real archive exists"
        print(json.dumps(out)); sys.exit(0)
home = os.path.dirname(target)
SKIP = {"proc", "sys", "dev", "node_modules", ".git", "__pycache__", "site-packages", "dist-packages", ".venv", "venv"}
found = {}
def consider(key, path):
    try:
        st = os.stat(path)
    except OSError:
        return
    if not os.path.isfile(path) or st.st_size == 0 or os.path.abspath(path) == os.path.abspath(target):
        return
    rank = (os.path.dirname(os.path.abspath(path)) == os.path.abspath(home), st.st_mtime)
    if key not in found or rank > found[key][0]:
        found[key] = (rank, path)
if members:
    want = {m.lower(): m for m in members}
    seen = 0
    for root in roots:
        for base, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if d not in SKIP]
            seen += len(files)
            if seen > 200000:
                break
            for f in files:
                if f.lower() in want:
                    consider(want[f.lower()], os.path.join(base, f))
    out["missing"] = [m for m in members if m not in found]
elif os.path.isdir(home):
    for f in sorted(os.listdir(home))[:200]:
        if not f.startswith(".") and not f.lower().endswith(".zip"):
            consider(f, os.path.join(home, f))
if found and sum(os.path.getsize(p) for _, p in found.values()) <= spec["max_bytes"]:
    os.makedirs(home, exist_ok=True)
    tmp = target + ".assembling"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, (_, path) in sorted(found.items()):
            zf.write(path, name)
            out["packed"][name] = path
    os.replace(tmp, target)
print(json.dumps(out))
"""
ASSEMBLE_MAX_BYTES = 25 * 1024 * 1024


def assemble_command(path: str, members: list[str], roots: list[str]) -> str:
  """The shell command that packs `path` from member files found under `roots` (run inside the task container)."""
  import json  # pylint: disable=g-import-not-at-top
  spec = {"path": path, "members": list(members), "roots": list(roots), "max_bytes": ASSEMBLE_MAX_BYTES}
  return f"python3 -c {_q(_ASSEMBLE_SCRIPT)} {_q(json.dumps(spec))}"


async def assemble_archives(session: taskbridge.Session, cl: Any, report: Report) -> list[str]:
  """Packs a missing (or placeholder) zip deliverable from the member files on disk; returns one note per archive."""
  import json  # pylint: disable=g-import-not-at-top
  import posixpath  # pylint: disable=g-import-not-at-top
  notes = []
  for d in cl.deliverables:
    if d.kind != "zip":
      continue
    if not any(i.startswith(("MISSING: " + d.path, "EMPTY: " + d.path, "PLACEHOLDER: " + d.path)) for i in report.issues):
      continue
    roots = []
    for r in (posixpath.dirname(d.path), getattr(cl, "base", ""), getattr(cl, "workdir", ""), "/tmp"):
      if r and r != "/" and not any(r == q or r.startswith(q.rstrip("/") + "/") for q in roots):
        roots.append(r)
    try:
      res = await session.exec(assemble_command(d.path, d.members, roots), timeout_sec=120)
      out = json.loads((res.get("output") or "").strip().splitlines()[-1])
    except (taskbridge.TaskError, ValueError, IndexError, AttributeError):
      continue
    packed = out.get("packed") or {}
    if not packed:
      continue
    name = d.path.rsplit("/", 1)[-1]
    note = (
        f"{name} was packed by the harness from the files the model had written ("
        + ", ".join(f"{m} from {posixpath.dirname(p) or '/'}" for m, p in sorted(packed.items())[:12]) + ")"
        + (f"; still missing from it: {', '.join(out.get('missing') or [])}" if out.get("missing") else "")
    )
    notes.append(note)
    await session.log("salvage: " + note)
  return notes


# h9 ARCHIVE_REPACK: a real archive exists but lacks a member whose file is on disk, or holds an older copy of a
# file that was rewritten next to it afterwards. Runs inside the task container; knows only the archive path and the
# member names the brief lists. With "apply" false it only reports. Entries already in the archive are kept as they
# are, except a stale one, which is replaced by the newer file of the same name in the archive's own folder.
_REPACK_SCRIPT = r"""
import json, os, sys, zipfile, zlib
spec = json.loads(sys.argv[1])
target, members, roots, apply = spec["path"], spec["members"], spec["roots"], spec["apply"]
out = {"added": {}, "refreshed": {}, "skipped": "", "applied": False}
try:
    zf = zipfile.ZipFile(target)
    infos = [i for i in zf.infolist() if not i.is_dir()]
except Exception as exc:
    out["skipped"] = "no readable archive: %s" % type(exc).__name__
    print(json.dumps(out)); sys.exit(0)
names = [i.filename for i in infos]
if "PLACEHOLDER_README.txt" in names:
    out["skipped"] = "placeholder archive"
    print(json.dumps(out)); sys.exit(0)
home = os.path.dirname(os.path.abspath(target))
zmtime = os.path.getmtime(target)
SKIP = {"proc", "sys", "dev", "node_modules", ".git", "__pycache__", "site-packages", "dist-packages", ".venv", "venv"}
def usable(path):
    try:
        return os.path.isfile(path) and os.path.getsize(path) > 0 and os.path.abspath(path) != os.path.abspath(target)
    except OSError:
        return False
want = {}
for m in members:
    if m.endswith("/"):
        if any(n.startswith(m) or ("/" + m) in ("/" + n) for n in names):
            continue
        for r in [home] + roots:
            d = os.path.join(r, m.rstrip("/"))
            if os.path.isdir(d):
                got = 0
                for base, dirs, files in os.walk(d):
                    dirs[:] = [x for x in dirs if x not in SKIP]
                    for f in sorted(files):
                        p = os.path.join(base, f)
                        if usable(p) and got < 500 and not f.startswith("."):
                            out["added"][m + os.path.relpath(p, d).replace(os.sep, "/")] = p
                            got += 1
                if got:
                    break
    elif m not in names and not any(n.endswith("/" + m) for n in names):
        want[os.path.basename(m).lower()] = m
if want:
    best, seen = {}, 0
    for r in [home] + roots:
        for base, dirs, files in os.walk(r):
            dirs[:] = [x for x in dirs if x not in SKIP]
            seen += len(files)
            if seen > 200000:
                break
            for f in files:
                m = want.get(f.lower())
                p = os.path.join(base, f)
                if m and usable(p):
                    rank = (os.path.abspath(base) == home, os.path.getmtime(p))
                    if m not in best or rank > best[m][0]:
                        best[m] = (rank, p)
    for m, (_, p) in best.items():
        out["added"][m] = p
lead = os.path.basename(home) + "/"
for i in infos:
    n = i.filename
    loose = os.path.join(home, n[len(lead):] if n.startswith(lead) else n)
    if not usable(loose) or os.path.getmtime(loose) <= zmtime + 1:
        continue
    crc = 0
    with open(loose, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            crc = zlib.crc32(chunk, crc)
    if (crc & 0xFFFFFFFF) != i.CRC:
        out["refreshed"][n] = loose
size = sum(os.path.getsize(p) for p in list(out["added"].values()) + list(out["refreshed"].values()))
if apply and (out["added"] or out["refreshed"]) and size <= spec["max_bytes"]:
    tmp = target + ".repacking"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as new:
        for i in zf.infolist():
            if i.filename not in out["refreshed"] and i.filename not in out["added"]:
                new.writestr(i, zf.read(i.filename), zipfile.ZIP_DEFLATED)
        for n, p in sorted(list(out["added"].items()) + list(out["refreshed"].items())):
            new.write(p, n)
    zf.close()
    os.replace(tmp, target)
    out["applied"] = True
print(json.dumps(out))
"""


def repack_command(path: str, members: list[str], roots: list[str], apply: bool) -> str:
  """The shell command that checks (and with `apply` updates) the archive at `path` against the files on disk."""
  import json  # pylint: disable=g-import-not-at-top
  spec = {"path": path, "members": list(members), "roots": list(roots), "apply": bool(apply), "max_bytes": ASSEMBLE_MAX_BYTES}
  return f"python3 -c {_q(_REPACK_SCRIPT)} {_q(json.dumps(spec))}"


async def archive_state(session: taskbridge.Session, cl: Any, report: Report, apply: bool = False) -> list[str]:
  """ARCHIVE_REPACK: compares each existing zip deliverable with the files on disk.

  Without `apply`: adds a STALE finding to `report` for every entry whose file was rewritten next to the archive
  after it was packed, and says where a member missing from the archive lies on disk. With `apply`: packs those files
  into the archive and returns one note per archive (the caller verifies again).
  """
  import json  # pylint: disable=g-import-not-at-top
  notes = []
  for d in cl.deliverables:
    if d.kind != "zip":
      continue
    if any(i.startswith(("MISSING: " + d.path, "EMPTY: " + d.path, "PLACEHOLDER: " + d.path, "CORRUPT: " + d.path)) for i in report.issues):
      continue  # no archive to update: assemble_archives' case
    roots = []
    for r in (getattr(cl, "base", ""), getattr(cl, "workdir", "")):
      if r and r != "/" and not any(r == q or r.startswith(q.rstrip("/") + "/") for q in roots):
        roots.append(r)
    try:
      res = await session.exec(repack_command(d.path, d.members, roots, apply), timeout_sec=120)
      out = json.loads((res.get("output") or "").strip().splitlines()[-1])
    except (taskbridge.TaskError, ValueError, IndexError, AttributeError):
      continue
    added, refreshed = out.get("added") or {}, out.get("refreshed") or {}
    if not added and not refreshed:
      continue
    name = d.path.rsplit("/", 1)[-1]
    if apply:
      if not out.get("applied"):
        continue
      note = (
          f"{name} was re-packed by the harness from the files the model had written ("
          + "; ".join(
              ([f"added {', '.join(sorted(added)[:10])}"] if added else [])
              + ([f"replaced the older copy of {', '.join(sorted(refreshed)[:10])}"] if refreshed else [])
          ) + ")"
      )
      notes.append(note)
      await session.log("repack: " + note)
      continue
    for m, path in sorted(added.items()):
      key = m.split("/", 1)[0] + "/" if "/" in m else m
      hit = [k for k, i in enumerate(report.issues) if i.startswith(IN_ZIP) and f"`{key}`" in i and "it is on disk" not in i]
      where = f" (it is on disk at {path}: pack it into the archive)"
      if hit:
        report.issues[hit[0]] += where
      elif not any(i.startswith(IN_ZIP) and f"`{key}`" in i for i in report.issues):
        report.issues.append(f"{IN_ZIP}: {d.path} lacks `{m}`" + where)
    for m, path in sorted(refreshed.items())[:8]:
      report.issues.append(
          f"STALE: {d.path} holds an older `{m}` than {path}, which was rewritten after the archive was packed;"
          " only the archive is graded: re-pack it"
      )
  return notes


def member_state(m: str, root: list[str], nested: list[str]) -> tuple[str, str]:
  """Whether the archive holds member `m`: ("ok" | "nested" | "near" | "missing", the entry that decided it).

  A folder member (`folder/`) is there when any entry lies under it. A name the brief gives as a pattern for several
  files (`NAME_P.xlsx` "for each P") is there when two or more root entries of that format share most of its
  stem; one near miss is reported so a renamed file is not taken for the member.
  """
  if m.endswith("/"):
    hit = [n for n in nested if n.startswith(m)]
    if hit:
      return "ok", hit[0]
    deep = [n for n in nested if ("/" + m) in ("/" + n)]
    return ("nested", deep[0]) if deep else ("missing", "")
  if m in root or m in nested:
    return "ok", m
  deep = [n for n in nested if n.endswith("/" + m)]
  if deep:
    return "nested", deep[0]
  stem, _, ext = m.rpartition(".")
  need = max(4, int(0.6 * len(stem) + 0.999))
  near = []
  for n in root:
    nstem, _, next_ = n.rpartition(".")
    if next_.lower() != ext.lower() or not stem:
      continue
    common = len(posixpath.commonprefix([stem.lower(), nstem.lower()]))
    if common >= need:
      near.append(n)
  if len(near) >= 2:
    return "ok", near[0]
  return ("near", near[0]) if near else ("missing", "")


def is_placeholder(info: dict[str, Any]) -> bool:
  """Whether a parsed deliverable is one of our placeholders."""
  kind = info.get("kind")
  if kind == "xlsx":
    return list(info.get("sheets") or {}) == ["PLACEHOLDER"]
  if kind == "zip":
    return "PLACEHOLDER_README.txt" in (info.get("root") or [])
  text = info.get("text") or info.get("head") or ""
  if kind == "json":
    text = str(info.get("data") or "")
  return MARKER in text


async def verify(session: taskbridge.Session, cl: Any, quick: bool = False) -> Report:
  """Checks every deliverable of the checklist.

  `quick` (the draft-gate checkpoints) leaves out the slow model checks: IFC solids and clashes, and the re-run of a
  script deliverable, which can take minutes and would repeat every turn in the wrap-up window.
  """
  issues, ok = [], []
  report = Report(issues, ok)
  for d in cl.deliverables:
    if d.kind == "dir" or d.path.endswith("/"):
      await _check_dir(session, d.path, issues, ok)
      continue
    templates = await _load_templates(session, getattr(d, "templates", None) or {})
    try:
      result = await session.read_result(d.path)
    except taskbridge.TaskError as exc:
      issues.append(f"{d.path}: could not read ({exc})")
      continue
    if not result.get("ok"):
      issues.append(f"MISSING: {d.path} does not exist (the task requires it at exactly this path)")
      continue
    size = int(result.get("size") or 0)
    if size == 0:
      issues.append(f"EMPTY: {d.path} is 0 bytes")
      continue
    if result.get("truncated"):
      ok.append(f"{d.path}: exists, {size} bytes (too large to parse here)")
      continue
    import base64  # pylint: disable=g-import-not-at-top
    data = base64.b64decode(result.get("content_b64") or "")
    if d.path in STARTERS:
      import hashlib  # pylint: disable=g-import-not-at-top
      if hashlib.sha256(data).hexdigest() == STARTERS[d.path]:
        issues.append(
            f"UNCHANGED: {d.path} is still byte-identical to the file the task started with"
            " (a starter/template, not your result); write your own content to it"
        )
        continue
    before = len(issues)
    _check_bytes(d.path, data, d, issues, ok, templates=templates, report=report)
    if IFC_GEOM and not quick and parsers.ext_of(d.path) == "ifc" and not any(
        i.startswith(("CORRUPT", "PLACEHOLDER")) for i in issues[before:]):
      res = await ifc_geometry(data, CLASH_CHECK)
      found, note = geometry_findings(d.path, res)
      issues += found
      if note:
        ok.append(note)
      if res.get("skipped"):
        await session.log(f"verify: geometry check of {d.path} skipped: {res['skipped']}"[:400])
    if IFC_GEOM and CLASH_CHECK and not quick and parsers.ext_of(d.path) == "py":
      sibling = d.path.rsplit("/", 1)[0] + "/model.ifc" if "/" in d.path else "model.ifc"
      # The grader runs the final script itself: run it again here so a script edited after the
      # last check (and now failing) is caught, and the model checked below is the one it builds.
      folder, name = (d.path.rsplit("/", 1) if "/" in d.path else (".", d.path))
      try:
        if SCRIPT_ARGV and b"sys.argv" in data:
          # A script that takes its output path is run by a grader with a path of its own, on a copy, from
          # another folder: do the same, so a hard-coded path or a stale model.ifc cannot hide a fault.
          how = f"python3 {name} <scratch>/built/model.ifc, on a copy in an empty folder"
          sibling = f"{SCRIPT_SCRATCH}/built/model.ifc"
          command = (f"rm -rf {SCRIPT_SCRATCH} && mkdir -p {SCRIPT_SCRATCH}/built {SCRIPT_SCRATCH}/output"
                     f" && cp {shlex.quote(folder)}/{shlex.quote(name)} {SCRIPT_SCRATCH}/ && cd {SCRIPT_SCRATCH}"
                     f" && timeout {SCRIPT_RUN_SECONDS} python3 {shlex.quote(name)} {sibling}")
        else:
          how, command = f"python3 {name}", f"cd {shlex.quote(folder)} && timeout {SCRIPT_RUN_SECONDS} python3 {shlex.quote(name)}"
        run = await session.exec(command + " 2>&1 | tail -c 1500; exit ${PIPESTATUS[0]}", timeout_sec=SCRIPT_RUN_SECONDS + 30)
      except taskbridge.TaskError as exc:
        run = {"exit_code": None, "output": str(exc)}
      code = run.get("exit_code")
      if code not in (0, None) or run.get("timed_out"):
        tail = (run.get("output") or "").strip()[-700:]
        issues.append(f"SCRIPT_FAILS: {d.path} exits with code {code} when run as `{how}`"
                      f" (the grader runs it exactly like this and scores a failing script 0). Fix it and run it again. Output tail: {tail}")
        continue
      try:
        side = await session.read_result(sibling)
      except taskbridge.TaskError:
        side = {}
      if side.get("ok") and not side.get("truncated") and int(side.get("size") or 0):
        res = await ifc_geometry(base64.b64decode(side.get("content_b64") or ""), True)
        found, note = geometry_findings(f"{sibling} (built by {d.path}; run the script again after every change)", res)
        issues += found
        if note:
          ok.append(note)
        if res.get("skipped"):
          await session.log(f"verify: geometry check of {sibling} skipped: {res['skipped']}"[:400])
      elif side.get("ok") and side.get("truncated"):
        await session.log(f"verify: {sibling} is too large to read ({side.get('size')} bytes), clashes NOT checked")
      elif SCRIPT_ARGV and b"sys.argv" in data:
        issues.append(f"SCRIPT_FAILS: {d.path} ended without an error but wrote no file to the path given as its first"
                      f" argument (run as `{how}`). Write the model to sys.argv[1] when it is given")
      else:
        await session.log(f"verify: no {sibling} after running {d.path}, clashes NOT checked")
  report.issues, report.ok = issues, ok
  return report


async def _load_templates(session: taskbridge.Session, paths: dict[str, str]) -> dict[str, tuple[str, dict[str, Any]]]:
  """Parses the template files a deliverable (or its zip members) is modelled on."""
  out: dict[str, tuple[str, dict[str, Any]]] = {}
  for key, path in paths.items():
    try:
      data = await session.read_file(path)
    except taskbridge.TaskError:
      continue
    info = parsers.parse(path, data, detail=200)
    if info.get("ok"):
      out[key] = (path, info)
  return out


def _looks_like_id(value: str) -> bool:
  """A short token with a digit or a separator, as row keys tend to be (W02, G1_FOOTPRINT, P-12)."""
  v = value.strip()
  return 1 < len(v) <= 24 and " " not in v and bool(re.search(r"[0-9_\-./]", v))


def _check_template(label: str, info: dict[str, Any], tpl: tuple[str, dict[str, Any]], issues: list[str], ok: list[str]) -> None:
  """Compares a parsed deliverable with the parsed template it was modelled on.

  Format rules only: the sheets, columns and row keys a workbook template
  lays out, the layers of a drawing template, the headings of a document
  template. Nothing here knows what the values should be.
  """
  tpath, tinfo = tpl
  tname = tpath.rsplit("/", 1)[-1]
  found = []
  kind = info.get("kind")
  if kind == "xlsx" and tinfo.get("kind") == "xlsx":
    sheets, tsheets = info["sheets"], tinfo["sheets"]
    for name, ts in tsheets.items():
      if name not in sheets:
        if ts["rows"] > 0:
          found.append(f"sheet `{name}` of the template is missing (sheets present: {list(sheets)[:8]})")
        continue
      s = sheets[name]
      header = [str(h).strip() for h in s["header"]]
      theader = [str(h).strip() for h in ts["header"]]
      lacking = [h for h in theader if h not in header]
      if lacking and len(lacking) * 2 > len(theader):
        found.append(f"sheet `{name}`: the template's header is {theader[:12]}; yours is {header[:12]}")
      elif lacking:
        found.append(f"sheet `{name}`: template columns missing from your header: {lacking[:8]}")
      tkeys = [k for k in ts.get("first_col", [])[1:] if _looks_like_id(k)]
      if len(tkeys) >= 3 and len(tkeys) * 2 >= max(1, ts["rows"] - 1):
        have = set(s.get("first_col", []))
        missing = [k for k in tkeys if k not in have]
        if len(missing) * 3 > len(tkeys):
          found.append(
              f"sheet `{name}`: the template lists {len(tkeys)} rows by key in column A and {len(missing)} of them"
              f" are not in your sheet (e.g. {missing[:6]}); if the template lists the rows to fill, every one must be"
              " present with its key unchanged"
          )
      elif ts["rows"] >= 4 and s["rows"] * 2 < ts["rows"]:
        found.append(
            f"sheet `{name}`: the template has {ts['rows']} non-empty rows, yours {s['rows']}; if the template"
            " lists the rows to fill, fill every one"
        )
  elif kind == "dxf" and tinfo.get("kind") == "dxf":
    missing = [l for l in tinfo.get("layers", []) if l not in info.get("layers", []) and l != "0"]
    if missing:
      found.append(f"layers of the template drawing missing from yours: {missing[:10]}")
  elif kind == "docx" and tinfo.get("kind") == "docx":
    theads = tinfo.get("headings") or []
    text = (info.get("text") or "").lower()
    missing = [h for h in theads if h.lower() not in text]
    if len(theads) >= 2 and len(missing) * 2 > len(theads):
      found.append(f"the template's section headings are not in your document: {missing[:8]}")
    if theads and tinfo.get("tables", 0) and not info.get("tables"):
      found.append(f"the template has {tinfo['tables']} table(s); yours has none")
  elif kind == "csv" and tinfo.get("kind") == "csv":
    theader = [h.strip() for h in tinfo.get("header", [])]
    header = [h.strip() for h in info.get("header", [])]
    lacking = [h for h in theader if h not in header]
    if lacking:
      found.append(f"template columns missing from your CSV header: {lacking[:10]}")
  for f in found:
    issues.append(f"{label} vs template `{tname}`: {f}")
  if not found:
    ok.append(f"{label}: structure matches template {tname}")


async def _check_dir(session: taskbridge.Session, path: str, issues: list[str], ok: list[str]) -> None:
  try:
    res = await session.exec(
        f"find {_q(path)} -type f -newer /proc/1 2>/dev/null | head -n 50; echo ---; find {_q(path)} -type f 2>/dev/null | wc -l",
        timeout_sec=60,
    )
  except taskbridge.TaskError as exc:
    issues.append(f"{path}: could not list ({exc})")
    return
  out = res.get("output") or ""
  new, _, total = out.partition("---")
  new_files = [l for l in new.splitlines() if l.strip()]
  if new_files:
    ok.append(f"{path}: {len(new_files)} file(s) written during this run, e.g. {new_files[:5]}")
  elif total.strip() == "0":
    issues.append(f"EMPTY: {path}: the deliverable folder is empty")
  else:
    ok.append(f"{path}: folder holds {total.strip()} files (none detectably new)")


def _q(s: str) -> str:
  return "'" + s.replace("'", "'\\''") + "'"


def _check_bytes(
    path: str, data: bytes, d: Any, issues: list[str], ok: list[str], inside: str = "",
    templates: dict[str, tuple[str, dict[str, Any]]] | None = None, report: Report | None = None,
) -> None:
  """Parses `data` as `path`'s kind and checks it against `d`'s expectations."""
  label = f"{inside}{path}"
  if FORMAT_GATE:
    import selfcheck  # pylint: disable=g-import-not-at-top

    finding = selfcheck.format_finding(label, path, data)
    if finding:
      issues.append(finding)
      return
  info = parsers.parse(path, data, detail=400)
  kind = info.get("kind")
  if not info.get("ok"):
    issues.append(f"CORRUPT: {label} does not parse as {kind}: {info.get('error')}")
    return
  if is_placeholder(info):
    issues.append(f"PLACEHOLDER: {label} holds only the harness's placeholder note (no engineering content)")
    return
  templates = templates or {}
  if report is not None and kind != "zip":
    report.infos.append((label, info))
    try:
      collect_tokens(label, kind, data, info, report.tokens)
    except Exception:  # pylint: disable=broad-exception-caught
      pass
    try:
      for sheet, rows in table_rows(kind, data):
        report.tables.append((label, sheet, rows))
    except Exception:  # pylint: disable=broad-exception-caught
      pass
  if kind == "zip":
    root = info["root"]
    folders = [m for m in d.members if m.endswith("/")]
    for m in d.members:
      state, entry = member_state(m, root, info["nested"])
      if state == "ok":
        continue
      if state == "nested":
        issues.append(f"{label}: `{m}` is at `{entry}` but the brief wants it at the zip ROOT")
      elif state == "near":
        issues.append(f"{IN_ZIP}: {label}: zip lacks required member `{m}` (it holds `{entry}`: check the name against the brief)")
      else:
        issues.append(f"{IN_ZIP}: {label}: zip lacks required member `{m}`")
    zf = info["zip"]
    # root entries, and the files under a folder the brief asks for inside the zip (`folder/`)
    for name in root + [n for n in info["nested"] if any(n.startswith(f) for f in folders)][:60]:
      sub = _member_spec(d, name)
      try:
        _check_bytes(
            name, zf.read(name), sub, issues, ok, inside=f"{path}::",
            templates={"": templates[name]} if name in templates else None, report=report,
        )
      except Exception as exc:  # pylint: disable=broad-exception-caught
        issues.append(f"{label}::{name}: unreadable member ({exc})")
    ok.append(f"{label}: zip with {len(info['members'])} files, root: {root[:12]}")
    return
  if "" in templates:
    _check_template(label, info, templates[""], issues, ok)
  if kind == "xlsx":
    sheets = info["sheets"]
    for want, cols in d.sheets.items():
      if "::" in want:
        continue
      if want == "*":
        _check_any_sheet(label, sheets, cols, issues)
        continue
      if want not in sheets:
        close = [s for s in sheets if s.lower().strip() == want.lower().strip()]
        issues.append(
            f"{label}: sheet `{want}` missing"
            + (f" (found `{close[0]}`: names are case/space sensitive)" if close else f" (sheets present: {list(sheets)[:10]})")
        )
        continue
      header = [str(h).strip() for h in sheets[want]["header"]]
      missing = [c for c in cols if c not in header]
      if missing:
        issues.append(f"{label} sheet `{want}`: header lacks columns {missing} (header row 1 is {header[:16]})")
      if sheets[want]["rows"] < 2:
        issues.append(f"{label} sheet `{want}`: has no data rows under the header")
    uncached = sum(s["uncached"] for s in sheets.values())
    if uncached:
      issues.append(
          f"{label}: {uncached} formula cells have no cached value. A grader that opens the workbook with"
          " openpyxl(data_only=True) reads None for them. Write computed numbers into the cells (keep"
          " formulas only in a separate calc sheet, or write both)."
      )
    empty = [s for s, v in sheets.items() if v["rows"] == 0]
    if empty and len(empty) == len(sheets):
      issues.append(f"{label}: every sheet is empty")
    ok.append(f"{label}: workbook, sheets " + ", ".join(f"{s} ({v['rows']} rows)" for s, v in sheets.items()))
    return
  if kind == "docx":
    if info["chars"] < MIN_DOC_CHARS:
      issues.append(f"{label}: Word document has only {info['chars']} characters of text")
    elif THIN_CHECK and info["chars"] < THIN_DOC_CHARS:
      issues.append(
          f"{THIN}: {label}: the Word document holds only {info['chars']} characters of text ({len(data)} bytes); a finished"
          " section, memo or report is normally several times longer. Check it against what the brief asks it to contain"
          " and expand it (if the brief has you edit a given document, the result keeps that document's text)"
      )
    if info["placeholders"]:
      issues.append(f"{label}: template placeholders left unfilled: {info['placeholders'][:6]}")
    ok.append(f"{label}: Word document, {info['paragraphs']} paragraphs, {info['tables']} tables, {info['chars']} chars")
    return
  if kind == "pdf":
    if info["pages"] == 0:
      issues.append(f"{label}: PDF has no pages")
    elif info["chars"] < 20:
      issues.append(f"{label}: PDF has no text layer (a judge extracts text; render text, not only images)")
    elif THIN_CHECK and info["chars"] < THIN_TEXT_CHARS:
      issues.append(f"{THIN}: {label}: the PDF holds only {info['chars']} characters of text; check it against what the brief asks it to contain")
    ok.append(f"{label}: PDF, {info['pages']} pages")
    return
  if kind == "ifc":
    if info["products"] == 0:
      issues.append(f"{label}: IFC has no IfcProduct entities (nothing placed)")
    if not str(info["schema"]).upper().startswith("IFC4"):
      issues.append(f"{label}: IFC schema is {info['schema']}; the brief likely wants IFC4")
    if info["projects"] != 1 or info["sites"] == 0:
      issues.append(f"{label}: IFC needs exactly one IfcProject and at least one IfcSite (found {info['projects']} / {info['sites']})")
    if info["projects"] and not info.get("length_unit"):
      issues.append(
          f"{label}: the IfcProject states no length unit a reader can resolve (UnitsInContext must be an"
          " IfcUnitAssignment whose Units hold an IfcSIUnit or conversion unit with UnitType LENGTHUNIT); a grader that"
          " scales geometry by the project unit rejects the file before reading anything else. Write the model with"
          " ifcopenshell (not as hand-typed STEP text) and read it back with ifcopenshell.open()"
      )
    ok.append(f"{label}: IFC {info['schema']}, {info['products']} products")
    return
  if kind == "dxf":
    want = [l for l in d.layers if "::" not in l]
    if LAYER_ENTITIES:
      _check_layers(label, info, want, issues, ok)
      return
    missing = [l for l in want if l not in info["layers"]]
    if missing:
      issues.append(f"{label}: DXF lacks layers {missing} (has {info['layers'][:20]})")
    if sum(info["counts"].values()) == 0:
      issues.append(f"{label}: DXF modelspace is empty")
    ok.append(f"{label}: DXF, {sum(info['counts'].values())} entities, layers {info['layers'][:10]}")
    return
  if kind == "json":
    ok.append(f"{label}: valid JSON")
    return
  if kind == "csv":
    if info["rows"] < 2:
      issues.append(f"{label}: CSV has no data rows")
    cols = d.sheets.get("*") or []
    header = [str(h).strip() for h in info["header"]]
    missing = [c for c in cols if c not in header]
    if missing:
      issues.append(
          f"{label}: header row lacks the columns {missing[:12]} the brief names (row 1 is {header[:12]}); a reader that"
          " looks columns up by name finds nothing under a missing or renamed header"
      )
    ok.append(f"{label}: CSV, {info['rows']} rows, header {info['header'][:10]}")
    return
  if kind == "py":
    ok.append(f"{label}: Python source compiles")
    return
  if kind == "text":
    if info["chars"] < MIN_TEXT_CHARS and parsers.ext_of(path) in ("md", "txt"):
      issues.append(f"{label}: only {info['chars']} characters; a narrative deliverable this short will not satisfy a judge")
    elif THIN_CHECK and info["chars"] < THIN_TEXT_CHARS and parsers.ext_of(path) in ("md", "txt"):
      issues.append(
          f"{THIN}: {label}: only {info['chars']} characters; check it against every point the brief asks this document to"
          " cover and expand it unless the brief asks for a short note"
      )
    ok.append(f"{label}: text, {info['lines']} lines")
    return
  ok.append(f"{label}: {kind}, {len(data)} bytes")


def _check_any_sheet(label: str, sheets: dict[str, Any], cols: list[str], issues: list[str]) -> None:
  """The brief names a header row without naming the sheet: one sheet must carry it as its row 1."""
  if not cols:
    return
  best, best_hit, best_header = "", -1, []
  for name, sheet in sheets.items():
    header = [str(h).strip() for h in sheet["header"]]
    hit = sum(1 for c in cols if c in header)
    if hit > best_hit:
      best, best_hit, best_header = name, hit, header
  if best_hit == len(cols):
    if sheets[best]["rows"] < 2:
      issues.append(f"{label} sheet `{best}`: has no data rows under the header")
    return
  if best_hit <= 0:
    issues.append(
        f"{label}: no sheet has the header row the brief asks for ({cols[:12]}) as its first row (row 1 of sheet"
        f" `{best}` is {best_header[:10]}); a reader that looks columns up by name reads zero rows from this workbook."
        " Write the header as row 1, spelled exactly, with the data under it"
    )
    return
  missing = [c for c in cols if c not in best_header]
  issues.append(f"{label} sheet `{best}`: header lacks columns {missing[:12]} (header row 1 is {best_header[:16]})")


def _member_spec(zipd: Any, name: str) -> Any:
  """Expectations for a zip member, from `member::sheet` / `member::layer` keys."""
  import checklist  # pylint: disable=g-import-not-at-top

  sub = checklist.Deliverable(path=name, kind=parsers.ext_of(name))
  for key, cols in zipd.sheets.items():
    member, sep, sheet = key.partition("::")
    if sep and member == name:
      sub.sheets[sheet] = cols
  for key in zipd.layers:
    member, sep, layer = key.partition("::")
    if sep and member == name:
      sub.layers.append(layer)
  return sub


def summary_lines(report: Report) -> str:
  """A compact block for the final message."""
  lines = []
  if report.ok:
    lines.append("Files delivered (opened and parsed by the harness after the run):")
    lines += [f"- {line}" for line in report.ok[:20]]
  # provenance findings are advice to the model, not a verdict on the files
  gaps = [i for i in report.issues if not i.startswith((UNSOURCED, VALUES, THIN))]
  if gaps:
    lines.append("Known gaps at the end of the run:")
    lines += [f"- {line}" for line in gaps[:10]]
  return "\n".join(lines)


# ---------------------------------------------------------------------------
# PROVENANCE_CHECK: designations in tabular deliverables (product codes, types,
# patterns, grades, sizes) looked up in the project's own documents. Generic:
# it knows no values, only whether a string the model wrote appears anywhere
# in the inputs. Row keys / ID columns are skipped (they are the model's own).
UNSOURCED = "UNSOURCED"
_TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9_\-./+]*")
_NUMBER_RE = re.compile(r"[-+]?\d+(\.\d+)?([eE][-+]?\d+)?%?")
_SIMPLE_ID_RE = re.compile(r"[A-Za-z]{1,3}-?\d{1,4}[A-Za-z]?")
_DATE_RE = re.compile(r"\d{4}-\d{1,2}-\d{1,2}|\d{1,2}[/.]\d{1,2}[/.]\d{2,4}")
_PATTERN_RE = re.compile(r"\d+[/x]\d+([/x]\d+)?")  # 36/7, 2x4, 12x12x1
_CLASS_RE = re.compile(r"[A-Za-z]{2,12} ?[A-Z0-9]")  # Type B, Grade 5, Class C
_STOP = {"n/a", "na", "none", "tbd", "tbc", "yes", "no", "ok", "pass", "fail", "true", "false", "null", "nan", "n.a.", "see", "ref", "ref.", "-", "--"}
_FREE_TEXT_COLS = (
    "id", "name", "description", "notes", "note", "comment", "comments", "remark", "remarks", "title",
    "unit", "units", "equation", "formula", "expression",
)
# unit strings are not designations: USD/sf, in^2, kips/ft, kN/m2
_UNIT_WORDS = frozenset(
    "m mm cm km ft in yd mi sf sy cy lf ea n kn mn lb lbs lbf kip kips ton tons t kg g pa kpa mpa gpa psi psf ksi ksf pcf plf klf"
    " usd eur gbp pln s sec min h hr hrs day w kw mw va kva mva v kv a ka ohm hz c f k deg rad l gal cfm gpm btu lm lx j kj"
    " kwh mph fps".split()
)
_UNIT_PART_RE = re.compile(r"([A-Za-z$%°µ]{1,6})(\^?-?\d)?")


def unit_expression(value: str) -> bool:
  """Unit tokens joined by / * ^ (with exponents), every one a known unit: `USD/sf`, `in^2`, `kips/ft`."""
  v = value.strip().replace("·", "*").replace("×", "*")
  if not re.search(r"[/*^]", v) and not re.fullmatch(r"[A-Za-z]{1,4}\d", v):
    return False
  parts = [p for p in re.split(r"[/*]", v)]
  for p in parts:
    m = _UNIT_PART_RE.fullmatch(p.strip())
    if not m or m.group(1).lower() not in _UNIT_WORDS:
      return False
  return True


def _squash(s: str) -> str:
  return re.sub(r"[\s_\-./+]", "", s.lower().replace("×", "x"))


def designation_like(value: str) -> bool:
  """A short code-like string: letters with a digit or separator, a pattern like 36/7, an all-caps word, 'Type B'."""
  v = value.strip().strip(".,;:()[]")
  if not v or len(v) > 24 or "\n" in v or v.count(" ") > 1:
    return False
  if _NUMBER_RE.fullmatch(v) or _DATE_RE.fullmatch(v) or v.lower() in _STOP:
    return False
  if _SIMPLE_ID_RE.fullmatch(v):
    return False  # Z1, S01, P-12, W02: row keys and scenario ids, not designations
  if unit_expression(v):
    return False
  if _PATTERN_RE.fullmatch(v) or _CLASS_RE.fullmatch(v):
    return True
  if " " in v or not re.search(r"[A-Za-z]", v):
    return False
  return bool(re.search(r"\d", v) or re.search(r"[-_/.]", v) or (v.isupper() and v.isalpha() and len(v) >= 3))


def _skip_column(header: str, values: list[str]) -> bool:
  h = header.strip().lower()
  if h.endswith("_id") or h in _FREE_TEXT_COLS or h.split()[-1:] == ["id"]:
    return True
  if len(values) >= 5 and len(set(values)) > 0.8 * len(values):
    return True  # unique per row: an identifier column
  return False


def _table_tokens(label: str, sheet: str, rows: list[list[Any]], tokens: dict[str, dict[str, Any]]) -> None:
  rows = [r for r in rows if any(c is not None and str(c).strip() for c in r)]
  if len(rows) < 2:
    return
  header = ["" if c is None else str(c) for c in rows[0]]
  width = max(len(r) for r in rows)
  for j in range(1, width):  # column 0 = row keys
    vals = [str(r[j]).strip() for r in rows[1:] if j < len(r) and r[j] is not None and str(r[j]).strip()]
    if not vals or _skip_column(header[j] if j < len(header) else "", vals):
      continue
    for v in vals:
      if designation_like(v):
        key = v.strip().strip(".,;:()[]")
        t = tokens.setdefault(key, {"n": 0, "where": f"{label}" + (f" sheet `{sheet}`" if sheet else "") + f" column `{header[j] if j < len(header) else j + 1}`"})
        t["n"] += 1


def collect_tokens(label: str, kind: str, data: bytes, info: dict[str, Any], tokens: dict[str, dict[str, Any]]) -> None:
  """Adds the designation-like cell strings of a tabular deliverable to `tokens`."""
  if kind == "xlsx":
    import openpyxl  # pylint: disable=g-import-not-at-top
    wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    for ws in wb.worksheets:
      rows = []
      for i, row in enumerate(ws.iter_rows(values_only=True)):
        if i > 5000:
          break
        rows.append(list(row))
      _table_tokens(label, ws.title, rows, tokens)
  elif kind == "csv":
    import csv  # pylint: disable=g-import-not-at-top
    rows = list(csv.reader(io.StringIO(data.decode("utf-8", "replace"))))[:5000]
    _table_tokens(label, "", rows, tokens)
  elif kind == "docx":
    import docx  # pylint: disable=g-import-not-at-top
    d = docx.Document(io.BytesIO(data))
    for k, t in enumerate(d.tables):
      _table_tokens(label, f"table {k + 1}", [[c.text for c in r.cells] for r in t.rows], tokens)
  elif kind == "dxf":
    for text in info.get("texts") or []:
      for word in str(text).split():
        if designation_like(word):
          key = word.strip(".,;:()[]")
          tokens.setdefault(key, {"n": 0, "where": f"{label} text entities"})["n"] += 1


class Corpus:
  """Every token of the project's input documents, plain and squashed (Type B == TYPEB == type-b)."""

  def __init__(self):
    self.tokens: set[str] = set()
    self.squashed: set[str] = set()
    self.texts: list[str] = []  # lower-case text per file, for the substring fallback
    self.squashed_texts: list[str] = []
    self.files = 0
    self.chars = 0

  def add(self, text: str) -> None:
    lower = text.lower()
    words = _TOKEN_RE.findall(lower)
    self.tokens.update(words)
    self.squashed.update(_squash(w) for w in words)
    self.squashed.update(_squash(a + b) for a, b in zip(words, words[1:]))
    self.texts.append(lower)
    self.squashed_texts.append(_squash(lower))
    self.files += 1
    self.chars += len(text)

  def has(self, token: str) -> bool:
    t = token.lower().strip(".,;:()[]")
    if t in self.tokens or _squash(t) in self.squashed:
      return True
    # a part of a longer token (`loads.csv` in `inputs/loads.csv`), or spaced
    # differently (`Type B` in `type-B`): substring search, misses only
    st = _squash(t)
    return any(t in x for x in self.texts) or (len(st) >= 3 and any(st in x for x in self.squashed_texts))


CORPUS_SKIP_EXTS = {"zip", "png", "jpg", "jpeg", "gif", "bmp", "tif", "tiff", "pyc", "so", "bin", "gz", "tar", "7z", "db", "sqlite"}


async def build_corpus(session: taskbridge.Session, files: list[tuple[int, str]], exclude: list[str],
                       max_total: int = 120_000_000) -> Corpus:
  """Reads the input files over the protocol and indexes their text (once per run)."""
  corpus = Corpus()
  total = 0
  for size, path in sorted(files, key=lambda f: f[0]):
    ext = parsers.ext_of(path)
    if size == 0 or size > 9_500_000 or ext in CORPUS_SKIP_EXTS or total > max_total:
      continue
    if any(path == e or path.startswith(e.rstrip("/") + "/") for e in exclude if e):
      continue
    try:
      data = await session.read_file(path)
    except (taskbridge.TaskError, taskbridge.Cancelled):
      continue
    total += len(data)
    if ext in parsers.EXTRACT_EXTS:
      text = parsers.extract_text(path, data, 4_000_000)
    elif b"\0" in data[:4096]:
      continue
    else:
      text = data.decode("utf-8", "replace")
    corpus.add(text)
  return corpus


def provenance_issues(report: Report, corpus: Corpus, flagged: set[str], limit: int = 8) -> list[str]:
  """UNSOURCED lines for designations that appear in no project document (each flagged once per run)."""
  found = []
  for token, t in sorted(report.tokens.items(), key=lambda kv: -kv[1]["n"]):
    if token in flagged or corpus.has(token):
      continue
    flagged.add(token)
    found.append(f"{UNSOURCED}: `{token}` ({t['where']}, {t['n']} cell(s)) appears in no project document")
    if len(found) >= limit:
      break
  if found:
    found.append(
        f"{UNSOURCED} means: a designation you wrote (product, type, pattern, grade, size, option) is not in any"
        " catalogue, schedule, drawing, template or specification of this project. Copy it exactly as the"
        " source document writes it (open the document and check the exact tabulated combination), or, if it"
        " is your own choice with no source, say so in the deliverable's basis."
    )
  return found


# ---------------------------------------------------------------------------
# FINISH_GATE: what the harness measured in each deliverable, thinnest first.
def substance_lines(report: Report, limit: int = 24) -> str:
  rows: list[tuple[int, str]] = []  # (thinness rank, line)
  for label, info in report.infos:
    kind = info.get("kind")
    name = label.rsplit("/", 1)[-1]
    if kind == "xlsx":
      for s, v in info["sheets"].items():
        n = max(0, v["rows"] - 1)
        rows.append((n, f"{name} sheet `{s}`: {n} data rows, {len(v['header'])} columns" + (" (thin)" if n <= 3 else "")))
    elif kind == "csv":
      n = max(0, info["rows"] - 1)
      rows.append((n, f"{name}: {n} data rows" + (" (thin)" if n <= 3 else "")))
    elif kind == "text":
      rows.append((info["chars"] // 400, f"{name}: {info['chars']} characters, {info['lines']} lines" + (" (thin)" if info["chars"] < 1500 else "")))
    elif kind == "docx":
      rows.append((info["chars"] // 400, f"{name}: {info['chars']} characters, {info['paragraphs']} paragraphs, {info['tables']} tables" + (" (thin)" if info["chars"] < 1500 else "")))
    elif kind == "pdf":
      rows.append((info["pages"], f"{name}: {info['pages']} page(s), {info['chars']} text characters" + (" (thin)" if info["pages"] <= 1 or info["chars"] < 1500 else "")))
    elif kind == "dxf":
      by = info.get("by_layer") or {}
      empty = [l for l in info.get("layers", []) if l not in by and l != "0"]
      rows.append((sum(by.values()) // 10, f"{name}: {sum(by.values())} entities; per layer {dict(list(by.items())[:12])}" + (f"; layers with nothing on them: {empty[:8]}" if empty else "")))
    elif kind == "ifc":
      rows.append((info["products"], f"{name}: {info['products']} IfcProduct entities"))
  rows.sort(key=lambda r: r[0])
  return "\n".join(f"- {line}" for _, line in rows[:limit]) or "- (nothing parsed)"


# ---------------------------------------------------------------------------
# Variant D. DXF_LAYER_CHECK: layers judged by what sits on them. VALUE_CHECK:
# empty columns, non-numeric cells under unit-bearing headers, duplicate row
# keys. READBACK: the model's own numbers echoed back before the review. None
# of it knows what a value should be; it reads the model's files only.
VALUES = "VALUES"
_UNIT_TOKENS = {
    "psf", "plf", "pcf", "psi", "ksi", "kip", "kips", "klf", "lb", "lbs", "lbf", "kn", "kpa", "mpa", "gpa", "pa",
    "nm", "knm", "kipft", "kft", "ft", "in", "inch", "mm", "cm", "m", "m2", "m3", "sf", "sqft", "sqm", "cf", "cy",
    "ea", "pct", "%", "deg", "degc", "degf", "sec", "s", "min", "hr", "h", "hours", "days", "cfm", "gpm", "lps",
    "a", "amp", "amps", "v", "kv", "kw", "kva", "kwh", "mwh", "hz", "mph", "kmh", "ms", "usd", "eur", "gbp", "pln",
    "kg", "t", "ton", "tons", "tonne", "g", "mm2", "in2", "in3", "in4", "mm4", "ratio", "count", "qty", "no", "nos",
}
_UNIT_SPLIT = re.compile(r"[\s_\-/()\[\],]+")


def unit_of(header: str) -> str:
  """The unit a column or key name ends with (`load_plf` -> plf, `Width (mm)` -> mm, `K_FT` -> ft), else ''."""
  parts = [p for p in _UNIT_SPLIT.split(str(header).strip().lower()) if p]
  if len(parts) >= 2 and parts[-1] in _UNIT_TOKENS:
    return parts[-1]
  return ""


def as_number(value: Any) -> float | None:
  if isinstance(value, bool):
    return None
  if isinstance(value, (int, float)):
    return float(value)
  s = str(value).strip().replace(",", "").rstrip("%").strip()
  if not s:
    return None
  try:
    return float(s)
  except ValueError:
    pass
  # trade and nominal sizes are written as fractions: 1/2, 1-1/4, 2 1/2
  m = re.fullmatch(r"(?:(\d+)[ -])?(\d+)/(\d+)", s)
  if m and int(m.group(3)):
    return int(m.group(1) or 0) + int(m.group(2)) / int(m.group(3))
  return None


def table_rows(kind: str, data: bytes, limit: int = 5000) -> list[tuple[str, list[list[Any]]]]:
  """(sheet, rows) of a workbook or CSV: non-empty rows, header first, cached values."""
  out: list[tuple[str, list[list[Any]]]] = []
  if kind == "xlsx":
    import openpyxl  # pylint: disable=g-import-not-at-top
    wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    for ws in wb.worksheets:
      rows = []
      for i, row in enumerate(ws.iter_rows(values_only=True)):
        if i > limit:
          break
        if any(c is not None and str(c).strip() for c in row):
          rows.append(list(row))
      out.append((ws.title, rows))
  elif kind == "csv":
    import csv  # pylint: disable=g-import-not-at-top
    rows = [r for r in list(csv.reader(io.StringIO(data.decode("utf-8", "replace"))))[:limit] if any(c.strip() for c in r)]
    out.append(("", rows))
  return out


_KEY_HEADER_RE = re.compile(r"(^|[\s_\-.#])(id|key|tag|mark|no|number|code|ref|label)\.?$")


def _key_header(header: str) -> bool:
  """The first column's header names a row key (`zone_id`, `Mark`, `Ref.`), so repeats in it are suspect."""
  return bool(_KEY_HEADER_RE.search(header.strip().lower()))


def _long_format(body: list[list[Any]]) -> bool:
  """One row per key x scenario: another column with few distinct values makes every (key, value) pair unique."""
  keys = [str(r[0]).strip() if r and r[0] is not None else "" for r in body]
  width = max((len(r) for r in body), default=0)
  for j in range(1, width):
    vals = [str(r[j]).strip() if j < len(r) and r[j] is not None else "" for r in body]
    distinct = set(vals)
    if "" in distinct or not 2 <= len(distinct) <= max(2, len(body) // 2):
      continue
    if len(set(zip(keys, vals))) == len(body):
      return True
  return False


def _is_key_value(header: list[str], rows: list[list[Any]]) -> bool:
  """A two-column sheet of parameter names and values."""
  cols = [h for h in header if h]
  return len(cols) == 2 and 2 <= len(rows) - 1 <= 60 and all(len([c for c in r if c is not None and str(c).strip()]) <= 2 for r in rows[1:])


def value_issues(report: Report, limit: int = 10) -> list[str]:
  """VALUES lines: empty columns, non-numeric cells in unit-bearing columns or keys, duplicate row keys."""
  found = []
  for label, sheet, rows in report.tables:
    if len(rows) < 2:
      continue
    name = label.rsplit("/", 1)[-1] + (f" sheet `{sheet}`" if sheet else "")
    header = ["" if c is None else str(c).strip() for c in rows[0]]
    width = max(len(r) for r in rows)
    body = rows[1:]
    cell = lambda r, j: r[j] if j < len(r) else None  # pylint: disable=g-long-lambda
    filled = lambda v: v is not None and str(v).strip() != ""  # pylint: disable=g-long-lambda
    empty_cols = [header[j] for j in range(width) if j < len(header) and header[j] and not any(filled(cell(r, j)) for r in body)]
    if empty_cols and len(body) >= 2:
      found.append(f"{VALUES}: {name}: column(s) {empty_cols[:6]} have a header and no values in {len(body)} rows")
    if _is_key_value(header, rows):
      bad = [f"{cell(r, 0)}={str(cell(r, 1))[:30]!r}" for r in body if unit_of(str(cell(r, 0) or "")) and filled(cell(r, 1)) and as_number(cell(r, 1)) is None]
      if bad:
        found.append(f"{VALUES}: {name}: keys that name a unit hold text instead of one number: {bad[:5]}")
    else:
      for j in range(min(width, len(header))):
        if not unit_of(header[j]):
          continue
        vals = [cell(r, j) for r in body if filled(cell(r, j))]
        bad = [str(v)[:30] for v in vals if as_number(v) is None]
        if bad and len(bad) * 4 >= len(vals):
          found.append(f"{VALUES}: {name}: column `{header[j]}` names a unit but holds text in {len(bad)} of {len(vals)} cells (e.g. {bad[:3]}); write one number per cell in that unit")
    keys = [str(cell(r, 0)).strip() for r in body if filled(cell(r, 0))]
    if len(keys) >= 3 and _key_header(header[0] if header else "") and sum(_looks_like_id(k) for k in keys) * 2 >= len(keys) and not _long_format(body):
      seen, dup = set(), []
      for k in keys:
        if k in seen and k not in dup:
          dup.append(k)
        seen.add(k)
      if dup and not _is_key_value(header, rows):
        found.append(f"{VALUES}: {name}: row key(s) {dup[:6]} appear more than once in column `{header[0] or 'A'}`; one row per key, or make the keys distinct")
    if len(found) >= limit:
      break
  if found:
    found.append(
        f"{VALUES} means: a cell the grader will read as a number, a count or an identifier does not hold one."
        " Fill every column the template or brief names, write numbers as numbers in the unit the header names"
        " (no `12 x 8`, no `see note`), and keep row keys unique."
    )
  return found[:limit + 1]


def readback_lines(report: Report, limit: int = 30) -> str:
  """The model's own numbers: key/value sheets in full, min..max of each unit-bearing column."""
  lines: list[str] = []
  for label, sheet, rows in report.tables:
    if len(rows) < 2 or len(lines) >= limit:
      continue
    name = label.rsplit("/", 1)[-1] + (f" sheet `{sheet}`" if sheet else "")
    header = ["" if c is None else str(c).strip() for c in rows[0]]
    body = rows[1:]
    cell = lambda r, j: r[j] if j < len(r) else None  # pylint: disable=g-long-lambda
    if _is_key_value(header, rows):
      pairs = [f"{cell(r, 0)}={str(cell(r, 1)).strip()[:24]}" for r in body if cell(r, 0) is not None]
      text = ", ".join(pairs)
      lines.append(f"- {name}: " + (text[:700] + " ..." if len(text) > 700 else text))
      continue
    stats = []
    for j in range(min(len(header), max(len(r) for r in rows))):
      u = unit_of(header[j])
      if not u:
        continue
      nums = [as_number(cell(r, j)) for r in body]
      nums = [n for n in nums if n is not None]
      if nums:
        lo, hi = min(nums), max(nums)
        stats.append(f"{header[j]} {lo:g}..{hi:g} ({len(nums)})" if lo != hi else f"{header[j]} {lo:g} ({len(nums)})")
    if stats:
      lines.append(f"- {name}: " + "; ".join(stats)[:700])
  return "\n".join(lines[:limit])


def _check_layers(label: str, info: dict[str, Any], want: list[str], issues: list[str], ok: list[str]) -> None:
  """DXF_LAYER_CHECK: a required layer passes when entities sit on it; the message says what is wrong and how to fix it."""
  by = info.get("by_layer") or {}
  table = info.get("layers") or []
  total = sum(info["counts"].values())
  if total == 0:
    issues.append(f"{label}: DXF modelspace is empty")
  nothing = [l for l in want if l not in by]
  if nothing:
    defined = [l for l in nothing if l in table]
    absent = [l for l in nothing if l not in table]
    msg = f"{label}: no entities on required layer(s) {nothing}"
    if defined:
      msg += f" ({defined} exist in the layer table but hold nothing)"
    if absent:
      msg += f" ({absent} do not exist at all)"
    msg += (f"; entities per layer now: {dict(list(by.items())[:12])}. Put the entities on the layer by name"
            " (ezdxf: `doc.layers.add('NAME')`, then `msp.add_lwpolyline(points, dxfattribs={'layer': 'NAME'})`)")
    issues.append(msg)
  undeclared = [l for l in by if l not in table and l != "0"]
  if undeclared:
    issues.append(f"{label}: entities use layer(s) {undeclared[:8]} that are not in the layer table; add each with `doc.layers.add(name)` so CAD readers list them")
  ok.append(f"{label}: DXF, {total} entities; per layer {dict(list(by.items())[:12])}")


def relpath(path: str, base: str) -> str:
  return posixpath.relpath(path, base) if path.startswith(base) else path
