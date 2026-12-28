# Copyright 2026 ple-sitecheck authors
# Licensed under the Apache License, Version 2.0; see LICENSE.

"""Unit tests of the round 4 switches; no server, no model.

TOOLBOX_PY (toolbox.py, the `toolbox_py` tool), IFC_GEOM_CHECK (verify.py) and
SELF_CHECK (selfcheck.py, the format gate in verify.py, the hooks in harness.py).

    python tests/test_round4.py
"""

from __future__ import annotations

import asyncio
import base64
import json
import os
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import checklist  # pylint: disable=g-import-not-at-top,wrong-import-position
import engine  # pylint: disable=g-import-not-at-top,wrong-import-position
import harness  # pylint: disable=g-import-not-at-top,wrong-import-position
import listpass  # pylint: disable=g-import-not-at-top,wrong-import-position
import selfcheck  # pylint: disable=g-import-not-at-top,wrong-import-position
import toolbox # pylint: disable=g-import-not-at-top,wrong-import-position
import verify  # pylint: disable=g-import-not-at-top,wrong-import-position

FAILS: list[str] = []


def check(cond: bool, what: str) -> None:
  print(("PASS: " if cond else "FAIL: ") + what)
  if not cond:
    FAILS.append(what)


class BoxSession:
  """The task container as a dict of files: what taskbridge.Session offers the toolbox and verify."""

  def __init__(self, files: dict[str, bytes] | None = None, workdir: str = "/app/job"):
    self.files = dict(files or {})
    self.workdir = workdir
    self.limits = {}
    self.mcp_servers = []
    self.instruction = ""
    self.final_message = ""
    self.logs: list[str] = []
    self.execs: list[str] = []
    self.exec_output = ""

  def time_left(self):
    return None

  async def log(self, text):
    self.logs.append(text)

  async def read_result(self, path):
    if path not in self.files:
      return {"ok": False, "error": f"{path}: no such regular file"}
    data = self.files[path]
    return {"ok": True, "content_b64": base64.b64encode(data).decode(), "size": len(data), "truncated": False}

  async def read_file(self, path):
    return self.files[path]

  async def write_file(self, path, data, append=False):
    data = data.encode() if isinstance(data, str) else bytes(data)
    self.files[path] = (self.files.get(path, b"") + data) if append else data
    return len(self.files[path])

  async def exec(self, command, timeout_sec=120):
    self.execs.append(command)
    return {"ok": True, "exit_code": 0, "output": self.exec_output, "timed_out": False}


BUILD_IFC = '''
import ifcopenshell, ifcopenshell.guid
f = ifcopenshell.file(schema="IFC4")
units = f.createIfcUnitAssignment([f.createIfcSIUnit(None, "LENGTHUNIT", None, "METRE")])
origin = f.createIfcAxis2Placement3D(f.createIfcCartesianPoint((0.0, 0.0, 0.0)), None, None)
context = f.createIfcGeometricRepresentationContext(None, "Model", 3, 1e-5, origin, None)
project = f.createIfcProject(ifcopenshell.guid.new(), None, "P", None, None, None, None, [context], units)
site = f.createIfcSite(ifcopenshell.guid.new(), None, "S", None, None, f.createIfcLocalPlacement(None, origin))
f.createIfcRelAggregates(ifcopenshell.guid.new(), None, None, None, project, [site])
WITH_BODY = %s
for n in range(3):
    body = None
    if WITH_BODY:
        profile = f.createIfcRectangleProfileDef("AREA", None, f.createIfcAxis2Placement2D(f.createIfcCartesianPoint((0.0, 0.0)), None), 4.0, 2.0)
        solid = f.createIfcExtrudedAreaSolid(profile, origin, f.createIfcDirection((0.0, 0.0, 1.0)), 3.0)
        body = f.createIfcProductDefinitionShape(None, None, [f.createIfcShapeRepresentation(context, "Body", "SweptSolid", [solid])])
    place = f.createIfcLocalPlacement(None, f.createIfcAxis2Placement3D(f.createIfcCartesianPoint((10.0 * n, 0.0, 0.0)), None, None))
    proxy = f.createIfcBuildingElementProxy(ifcopenshell.guid.new(), None, "B%%d" %% n, None, None, place, body, None, None)
    f.createIfcRelContainedInSpatialStructure(ifcopenshell.guid.new(), None, None, None, [proxy], site)
f.write("model.ifc")
g = ifcopenshell.open("model.ifc")
print("products", len(g.by_type("IfcProduct")), "schema", g.schema)
'''


async def main() -> int:
  # ---- TOOLBOX_PY: paths
  root = "/app/job/submission"
  check(toolbox.output_root(["/app/job/submission/model.ifc", "/app/job/submission/notes/basis.md"], "/app/job") == root
        and toolbox.output_root(["/app/job/out/a.xlsx", "/app/job/reports/b.md"], "/app/job") == "/app/job"
        and toolbox.output_root([], "/app/job") == "/app/job" and toolbox.output_root(["/a/x.md", "/b/y.md"], "/app/job") == "/app/job"
        and toolbox.output_root(["/app/job/out/"], "/app/job") == "/app/job/out",
        "toolbox: the output folder is the common folder of the deliverables, else the workdir")
  sess = BoxSession({"/app/job/docs/example.ifc": b"EXAMPLE", "/app/job/submission/model.ifc": b"OLD"})
  box = toolbox.Toolbox(sess, root, sess.workdir)
  check(box.relative("/app/job/submission/sub/a.ifc", True) == "sub/a.ifc" and box.relative("model.ifc", True) == "model.ifc"
        and box.relative("docs/example.ifc", False) == "example.ifc" and box.relative("submission/model.ifc", False) == "model.ifc",
        "toolbox: files under the output folder keep their relative path, other inputs their bare name")
  refused = []
  for bad in ("/etc/passwd", "/app/job/Task.md", "../x.ifc", "a/../../x.ifc", "/app/job/submission/../../x", ""):
    try:
      box.relative(bad, True)
    except toolbox.ToolboxError:
      refused.append(bad)
  check(len(refused) == 6, f"toolbox: an output path outside the output folder is refused (.., absolute, empty): {refused}")

  # ---- a run: inputs in, code, outputs back
  os.environ["MODEL_API_KEY"] = "sekret-xyz"
  os.environ["MODEL_PROXY_KEY"] = "sekret-abc"
  out = await box.run(
      "import os\nprint(open('example.ifc').read(), open('model.ifc').read())\n"
      "print('key', os.environ.get('MODEL_API_KEY'), os.environ.get('MODEL_PROXY_KEY'), sorted(k for k in os.environ if 'MODEL' in k or 'KEY' in k))\n"
      "os.makedirs('sub', exist_ok=True)\nopen('sub/new.txt', 'w').write('made in the toolbox')\nopen('keep.txt', 'w').write('k')\n",
      inputs=["docs/example.ifc", "/app/job/submission/model.ifc"], outputs=["sub/new.txt"],
  )
  check(out.startswith("exit code 0") and "EXAMPLE OLD" in out, f"toolbox: inputs are copied in and the script's output comes back: {out[:200]!r}")
  check(sess.files.get("/app/job/submission/sub/new.txt") == b"made in the toolbox" and "/app/job/submission/keep.txt" not in sess.files
        and "copied to the task container: /app/job/submission/sub/new.txt" in out,
        "toolbox: only the named outputs are copied, to the output folder")
  check("key None None []" in out and "sekret" not in out, "toolbox: the script's environment holds no MODEL_* or key variable")
  check("keep.txt" in out and "_toolbox_run_" not in out, "toolbox: the result lists the working directory's files")
  out = await box.run("print(open('keep.txt').read())")
  check(out.startswith("exit code 0\nk"), "toolbox: the working directory persists between calls")
  scratch = box.dir

  # ---- a real IFC built with the library, copied back, and read by the harness
  out = await box.run(BUILD_IFC % "True", outputs=["/app/job/submission/model.ifc"])
  model = sess.files.get("/app/job/submission/model.ifc", b"")
  check("products 4 schema IFC4" in out and model.startswith(b"ISO-10303-21") and len(model) > 500,
        f"toolbox: ifcopenshell builds a real IFC file that lands at the deliverable path: {out[:160]!r}")

  # ---- failures and limits
  out = await box.run("open('bad.txt', 'w').write('x')\nraise SystemExit(3)", outputs=["bad.txt"])
  check(out.startswith("exit code 3") and "no output was copied" in out and "/app/job/submission/bad.txt" not in sess.files,
        "toolbox: a failing script copies nothing")
  out = await box.run("print('nothing written')", outputs=["absent.bin"])
  check("NOT copied: absent.bin" in out, "toolbox: a named output the script did not write is reported")
  out = await box.run("import os\nos.symlink('/etc/hostname', 'leak.txt')", outputs=["leak.txt"])
  check("NOT copied: leak.txt" in out and "/app/job/submission/leak.txt" not in sess.files, f"toolbox: a symlink out of the working directory is not copied: {out[-200:]!r}")
  runs = box.runs
  out = await box.run("print(1)", outputs=["/etc/passwd"])
  check(out.startswith("error:") and "outside the task's output folder" in out and box.runs == runs, "toolbox: an output path outside the folder stops the call before anything runs")
  out = await box.run("print(1)", inputs=["/app/job/nope.csv"])
  check(out.startswith("error: input /app/job/nope.csv"), "toolbox: a missing input is an error, not an empty file")
  t0 = time.monotonic()
  out = await box.run("import time\nprint('started', flush=True)\nwhile True:\n    time.sleep(0.1)", timeout_sec=2)
  check("timed out after 2 s" in out and not out.startswith("exit code 0") and "started" in out and time.monotonic() - t0 < 12,
        f"toolbox: a script past its time limit is killed ({time.monotonic() - t0:.1f} s): {out[:60]!r}")
  out = await box.run("print('x' * 3_000_000)")
  check(len(out) < toolbox.OUTPUT_CHARS + 600 and "cut" in out, f"toolbox: the output is capped ({len(out)} chars of 3,000,000)")
  if os.name == "posix":
    out = await box.run("b = bytearray(3 * 1024 ** 3)\nprint('allocated', len(b))")
    check(not out.startswith("exit code 0") and "MemoryError" in out, f"toolbox: memory beyond the limit fails inside the script: {out[:80]!r}")
    out = await box.run("open('big.bin', 'wb').write(b'0' * (%d * 1024 * 1024 + 4096))" % toolbox.FILE_MB)
    check(not out.startswith("exit code 0") or f"big.bin ({toolbox.FILE_MB * 1024 * 1024} B)" in out, f"toolbox: a file cannot grow beyond the size limit: {out[:80]!r}")
  check(any(l.startswith("toolbox_py: exit 0") for l in sess.logs) and any("timed out" in l for l in sess.logs), "toolbox: every run leaves one line in the task log")
  box.close()
  check(not os.path.exists(scratch) and box.dir == "", "toolbox: close() removes the working directory")

  # ---- the tool in the engine
  plain = engine.Agent(sess, "sys", [{"role": "user", "content": "x"}])
  names = [t["function"]["name"] for t in plain.tools]
  check("toolbox_py" not in names and (await plain.run_tool("toolbox_py", {"code": "print(1)"})).startswith("error: there is no tool named"),
        "engine: without a toolbox the tool is neither offered nor run (the loop as before)")
  boxed = engine.Agent(sess, "sys", [{"role": "user", "content": "x"}])
  box2 = toolbox.Toolbox(sess, root, sess.workdir)
  boxed.use_toolbox(box2)
  boxed.use_toolbox(box2)
  names = [t["function"]["name"] for t in boxed.tools]
  out = await boxed.run_tool("toolbox_py", {"code": "open('t.txt', 'w').write('via the engine')", "outputs": ["t.txt"]})
  check(names.count("toolbox_py") == 1 and out.startswith("exit code 0") and sess.files.get("/app/job/submission/t.txt") == b"via the engine",
        "engine: with a toolbox the tool is offered once and runs through run_tool")
  out = await boxed.run_tool("toolbox_py", {"outputs": ["t.txt"]})
  check(out.startswith("error: toolbox_py needs"), f"engine: a call without code is an error message, not a crash: {out[:80]!r}")
  box2.close()
  text = toolbox.rules(root, "python 3.12\nmodules available: numpy shapely\nmodules missing: ifcopenshell cv2 pytesseract")
  check("ifcopenshell" in text and "The task container lacks ifcopenshell (" in text and "cv2" not in text and root in text,
        "toolbox: the opening names the libraries and what the task container lacks of them")
  hooks = harness.SiteHooks(sess, checklist.Checklist(workdir="/app/job", base="/app/job"))
  for _ in range(3):
    hooks.on_tool("toolbox_py", {}, "exit code 1\nTraceback (most recent call last)")
  check(hooks.err_streak == 3, "harness: failing toolbox runs count in the error streak like failing bash calls")

  # ---- IFC_GEOM_CHECK
  maker = toolbox.Toolbox(BoxSession(), "/out", "/out")
  await maker.run(BUILD_IFC % "True", outputs=["model.ifc"])
  good = maker.session.files["/out/model.ifc"]
  await maker.run(BUILD_IFC % "False", outputs=["model.ifc"])
  bare = maker.session.files["/out/model.ifc"]
  maker.close()
  res = await verify.ifc_geometry(good)
  issues, note = verify.geometry_findings("/out/model.ifc", res)
  check(res.get("opened") and res.get("shaped") == 3 and res.get("tried") == 3 and not res.get("failed") and not res.get("invalid")
        and issues == [] and "passes IFC schema validation" in note, f"geometry check: a model built with the library passes: {res}")
  issues, note = verify.geometry_findings("/out/model.ifc", await verify.ifc_geometry(bare))
  check(len(issues) == 1 and issues[0].startswith("GEOMETRY: /out/model.ifc: none of its 4 IfcProduct") and note == "",
        f"geometry check: products without any shape are reported: {issues}")
  # hand-typed STEP: an attribute left out of a line (everything after it shifts), as in a property set typed by hand
  text = good.decode()
  line = next(l for l in text.splitlines() if "IFCRELCONTAINEDINSPATIALSTRUCTURE" in l.upper())
  head, _, tail = line.partition("(")
  parts = tail.split(",")
  typed = text.replace(line, head + "(" + ",".join(parts[:1] + parts[2:]))
  res = await verify.ifc_geometry(typed.encode())
  issues, note = verify.geometry_findings("/out/model.ifc", res)
  check(res.get("invalid", 0) >= 1 and any(i.startswith("SCHEMA: /out/model.ifc") for i in issues) and note == "",
        f"geometry check: a hand-typed entity that breaks the schema is reported: {res.get('invalid')} violation(s)")
  zero = text.replace("IFCEXTRUDEDAREASOLID", "IFCEXTRUDEDAREASOLID").replace(",3.);", ",0.);")
  res = await verify.ifc_geometry(zero.encode())
  issues, _ = verify.geometry_findings("/out/model.ifc", res)
  check(bool(issues) and issues[0].startswith(("GEOMETRY", "SCHEMA")), f"geometry check: solids the kernel cannot build are reported: {res}")
  check(verify.geometry_findings("/x.ifc", {"skipped": "time limit"}) == ([], "") and verify.geometry_findings("/x.ifc", {"opened": False, "error": "boom"})[0][0].startswith("CORRUPT: /x.ifc"),
        "geometry check: a check that did not finish is no finding; a file that does not open is CORRUPT")
  cl = checklist.Checklist(workdir="/out", base="/out", deliverables=[checklist.Deliverable(path="/out/model.ifc", kind="ifc")])
  vs = BoxSession({"/out/model.ifc": typed.encode()})
  old = verify.IFC_GEOM
  try:
    verify.IFC_GEOM = False
    off = await verify.verify(vs, cl)
    verify.IFC_GEOM = True
    on = await verify.verify(vs, cl)
    quick = await verify.verify(vs, cl, quick=True)
    check(quick.issues == off.issues and len(on.issues) > len(off.issues), f"draft-gate checkpoints skip the slow IFC checks: {quick.issues}")
    vs.files["/out/model.ifc"] = good
    clean = await verify.verify(vs, cl)
  finally:
    verify.IFC_GEOM = old
  check(not any(i.startswith(("SCHEMA", "GEOMETRY")) for i in off.issues) and any(i.startswith("SCHEMA") for i in on.issues),
        f"verify: the schema finding appears only with IFC_GEOM_CHECK on: off {off.issues} / on {len(on.issues)} issue(s)")
  check(clean.issues == [] and any("passes IFC schema validation" in o for o in clean.ok), f"verify: a valid model stays clean with the check on: {clean.issues}")
  check("SCHEMA" in verify.summary_lines(on), "verify: an open schema finding is listed among the known gaps of the final message")

  # ---- CLASH_CHECK on a script deliverable: run it the way a grader does
  import subprocess  # pylint: disable=g-import-not-at-top
  import tempfile  # pylint: disable=g-import-not-at-top
  script = """
import sys, numpy as np, ifcopenshell, ifcopenshell.guid as g
import ifcopenshell.api.root as root, ifcopenshell.api.unit as unit, ifcopenshell.api.context as ctx
import ifcopenshell.api.geometry as geo
out, kinds = sys.argv[1] if len(sys.argv) > 1 else "elsewhere.ifc", %r
f = ifcopenshell.file(schema="IFC4")
root.create_entity(f, ifc_class="IfcProject", name="p"); unit.assign_unit(f)
body = ctx.add_context(f, context_type="Model", context_identifier="Body", target_view="MODEL_VIEW", parent=ctx.add_context(f, context_type="Model"))
for k in kinds:
    e = root.create_entity(f, ifc_class=k, name=k); geo.edit_object_placement(f, product=e, matrix=np.eye(4))
    r = geo.add_wall_representation(f, context=body, length=1, height=1, thickness=0.5)
    geo.assign_representation(f, product=e, representation=r)
%s
"""

  class ShellSession(BoxSession):
    """Files on disk under `root`, commands through bash."""

    async def exec(self, command, timeout_sec=120):
      env = dict(os.environ, PATH=os.path.dirname(sys.executable) + os.pathsep + os.environ["PATH"])
      p = subprocess.run(["bash", "-c", command], capture_output=True, text=True, timeout=timeout_sec, env=env)
      return {"exit_code": p.returncode, "output": p.stdout + p.stderr}

    async def read_result(self, path):
      if not os.path.exists(path):
        return {"ok": False, "error": "missing"}
      data = pathlib.Path(path).read_bytes()
      return {"ok": True, "content_b64": base64.b64encode(data).decode(), "size": len(data), "truncated": False}

  async def run_script(kinds, end, argv=True):
    with tempfile.TemporaryDirectory() as root:
      target = f"{root}/solution.py"
      pathlib.Path(target).write_text(script % (kinds, end))
      plan = checklist.Checklist(workdir=root, base=root, deliverables=[checklist.Deliverable(path=target, kind="py")])
      keep = verify.IFC_GEOM, verify.CLASH_CHECK, verify.SCRIPT_ARGV
      verify.IFC_GEOM, verify.CLASH_CHECK, verify.SCRIPT_ARGV = True, True, argv
      try:
        return (await verify.verify(ShellSession(), plan)).issues
      finally:
        verify.IFC_GEOM, verify.CLASH_CHECK, verify.SCRIPT_ARGV = keep

  hit, floor, silent, plain = await asyncio.gather(
      run_script(["IfcWall", "IfcPipeSegment"], "f.write(out)"), run_script(["IfcCovering", "IfcPipeSegment"], "f.write(out)"),
      run_script(["IfcWall"], ""), run_script(["IfcWall", "IfcPipeSegment"], "f.write(out)", argv=False))
  check(any(i.startswith("CLASH") and "1 pair" in i for i in hit), f"script: the model written to sys.argv[1] is the one checked: {hit}")
  check(not any(i.startswith(("CLASH", "SCRIPT_FAILS")) for i in floor), f"script: a pipe through a floor covering is no clash: {floor}")
  check(any("wrote no file" in i for i in silent), f"script: a run that writes nothing is reported: {silent}")
  check(not any(i.startswith("SCRIPT_FAILS") for i in plain), f"script: without sys.argv in the brief the script runs as before: {plain}")

  # ---- SELF_CHECK: the file
  def sc(obj) -> bytes:
    return json.dumps(obj).encode()

  met = {"constraint": "no overlap", "measured": 0, "limit": "== 0", "pass": True, "how": "pairwise boxes"}
  unmet = {"constraint": "rows served", "measured": 0.5, "limit": ">= 0.8", "pass": False}
  check(selfcheck.assess(None)[0] == "missing" and selfcheck.assess(b"  ")[0] == "missing" and selfcheck.assess(b"{not json")[0] == "invalid"
        and selfcheck.assess(sc({"checks": []}))[0] == "empty" and selfcheck.assess(sc([]))[0] == "empty" and selfcheck.assess(sc({"summary": "fine"}))[0] == "invalid"
        and selfcheck.assess(sc({"checks": "all good"}))[0] == "invalid" and selfcheck.assess(sc({"checks": ["ok"]}))[0] == "invalid",
        "self-check: a missing, unreadable or empty file is not a self-check")
  check(selfcheck.assess(sc({"checks": [], "no_hard_constraints": "a memo; the brief sets no limit"})) == ("ok", ["no hard constraint: a memo; the brief sets no limit"], 0),
        "self-check: no check with a stated reason is accepted")
  check(selfcheck.assess(sc({"checks": [met, met]})) == ("ok", [], 2) and selfcheck.assess(sc([met])) == ("ok", [], 1), "self-check: every row met is ok (object or bare list)")
  state, lines, rows = selfcheck.assess(sc({"checks": [met, unmet]}))
  check(state == "failing" and rows == 2 and len(lines) == 1 and lines[0].startswith("rows served: measured 0.5, limit >= 0.8 (NOT met)"), f"self-check: an unmet row is reported with its numbers: {lines}")
  state, lines, _ = selfcheck.assess(sc({"checks": [{"constraint": "headroom", "limit": ">= 2600", "pass": True}, {"name": "runtime", "value": 12, "target": "<= 300"}]}))
  check(state == "failing" and "not measured" in lines[0] and "no pass/fail given" in lines[1], f"self-check: a row without a measured value or without a verdict does not count as met: {lines}")
  check(selfcheck.assess(sc({"results": [{"name": "a", "value": 3, "threshold": "<= 5", "passed": "PASS"}, {"check": "b", "actual": 0, "status": "ok"}]}))[0] == "ok"
        and selfcheck.assess(sc({"checks": [{"constraint": "c", "measured": 9, "pass": "fail"}]}))[0] == "failing",
        "self-check: common spellings of the keys and of the verdict are read")
  out = "1700000100 /tmp/harness_selfcheck.json\n1700000200 /out/model.ifc\n1700000050 /out/report.md\n"
  check(selfcheck.stale(out, "/tmp/harness_selfcheck.json", ["/out/model.ifc", "/out/report.md", "/out/absent.csv"]) == ["/out/model.ifc"]
        and selfcheck.stale("", "/tmp/harness_selfcheck.json", ["/out/model.ifc"]) == []
        and selfcheck.assess(sc({"checks": [met]}), ["/out/model.ifc"]) == ("stale", ["/out/model.ifc"], 1)
        and selfcheck.assess(sc({"checks": [unmet]}), ["/out/model.ifc"])[0] == "failing",
        "self-check: a deliverable written after the file makes it stale; an unmet row comes first")
  p_missing = selfcheck.prompt("missing", [], 1, 3, ["every row served by all three services"], path="/tmp/sc.json")
  p_failing = selfcheck.prompt("failing", [f"c{i}: NOT met" for i in range(20)], 2, 3, path="/tmp/sc.json")
  p_stale = selfcheck.prompt("stale", ["/out/model.ifc"], 3, 3, path="/tmp/sc.json")
  check("`/tmp/sc.json` does not exist" in p_missing and "every row served by all three services" in p_missing and p_missing.endswith("(self-check round 1 of 3)")
        and "NOT met" in p_failing and "... and 8 more" in p_failing and p_failing.endswith("(self-check round 2 of 3)")
        and "older than these deliverables" in p_stale and "`/out/model.ifc`" in p_stale,
        "self-check: the prompts name the file, the rows and the round")
  check("`" + selfcheck.PATH + "`" in selfcheck.rules() and "{path}" not in selfcheck.rules() and '{"checks": [], "no_hard_constraints": "why"}' in selfcheck.rules(),
        "self-check: the opening rules name the file and show the JSON shape")

  # ---- the format gate
  script = b"import sys\nimport ifcopenshell\n\ndef main():\n    f = ifcopenshell.file()\n    f.write(sys.argv[1])\n\nmain()\n"
  check(selfcheck.looks_like_python(script) and not selfcheck.looks_like_python(b"a,b,c\n1,2,3\n4,5,6\n7,8,9\n") and not selfcheck.looks_like_python(b'{"a": [1, 2],\n "b": true,\n "c": null}\n')
        and not selfcheck.looks_like_python(good) and not selfcheck.looks_like_python(b"\x89PNG\r\n\x1a\n\0\0\0") and not selfcheck.looks_like_python(b"Design basis\n\nThe import of fill is limited.\nSee class A.\n"),
        "format gate: a script is told from csv, json, IFC, binary and prose")
  check(selfcheck.format_finding("/out/model.ifc", "/out/model.ifc", script).startswith("CORRUPT: /out/model.ifc holds Python source, not ifc data")
        and selfcheck.format_finding("/out/routes.csv", "/out/routes.csv", script).startswith("CORRUPT: /out/routes.csv holds Python source")
        and selfcheck.format_finding("/out/solution.py", "/out/solution.py", script) == "" and selfcheck.format_finding("/out/notes.md", "/out/notes.md", script) == ""
        and selfcheck.format_finding("/out/model.ifc", "/out/model.ifc", good) == "",
        "format gate: a script at a data path is CORRUPT; a script deliverable and a real model are not")
  check(selfcheck.format_finding("/out/model.step", "/out/model.step", b"solid block\n facet normal 0 0 1\n").startswith("CORRUPT: /out/model.step is not a step file")
        and selfcheck.format_finding("/out/plan.png", "/out/plan.png", b"<svg xmlns='http://www.w3.org/2000/svg'/>").startswith("CORRUPT")
        and selfcheck.format_finding("/out/model.stp", "/out/model.stp", b"\nISO-10303-21;\nHEADER;") == "" and selfcheck.format_finding("/out/data.bin", "/out/data.bin", b"anything") == "",
        "format gate: a file that does not start as its format does is CORRUPT; unknown formats pass")
  cl_csv = checklist.Checklist(workdir="/out", base="/out", deliverables=[checklist.Deliverable(path="/out/routes.csv", kind="csv")])
  fs = BoxSession({"/out/routes.csv": script})
  old_gate = verify.FORMAT_GATE
  try:
    verify.FORMAT_GATE = False
    gate_off = await verify.verify(fs, cl_csv)
    verify.FORMAT_GATE = True
    gate_on = await verify.verify(fs, cl_csv)
  finally:
    verify.FORMAT_GATE = old_gate
  check(not any("Python source" in i for i in gate_off.issues) and len(gate_on.issues) == 1 and gate_on.issues[0].startswith("CORRUPT: /out/routes.csv holds Python source"),
        f"verify: the format gate acts only with SELF_CHECK on: off {gate_off.issues} / on {gate_on.issues[0][:60]}")

  # ---- the finish is refused while the self-check is missing or failing, SELF_CHECK_ROUNDS times at most
  report_md = ("# Report\n\n" + "Basis and results of the check, with the governing clause and the inputs. " * 16).encode()
  cl_sc = checklist.Checklist(workdir="/out", base="/out", deliverables=[checklist.Deliverable(path="/out/report.md", kind="md")],
                              requirements=["utilisation of every member at most 1.0"])
  saved = (harness.SELF_CHECK, harness.ENG_REVIEW, selfcheck.ROUNDS, harness.TURN_EXTEND_ROUNDS, harness.FINISH_GATE)
  harness.ENG_REVIEW, harness.FINISH_GATE, selfcheck.ROUNDS = False, False, 3
  try:
    harness.SELF_CHECK = False
    s_off = BoxSession({"/out/report.md": report_md})
    h_off = harness.SiteHooks(s_off, cl_sc)
    check(await h_off.on_final("done", 5) is None and h_off.sc_rounds == 0 and not any("selfcheck" in l for l in s_off.logs) and not s_off.execs,
          "SELF_CHECK off: the finish is accepted as before and the file is never read")
    harness.SELF_CHECK = True
    s1 = BoxSession({"/out/report.md": report_md})
    h1 = harness.SiteHooks(s1, cl_sc)
    r1 = await h1.on_final("done", 5)
    check(r1 is not None and "does not exist" in r1 and "utilisation of every member at most 1.0" in r1 and h1.sc_rounds == 1 and h1.sc_state == "missing",
          "SELF_CHECK: a finish without the self-check file is refused, with the checklist's requirements in the prompt")
    s1.files[selfcheck.PATH] = sc({"checks": [met, unmet]})
    r2 = await h1.on_final("done", 9)
    check(r2 is not None and "NOT met" in r2 and "rows served: measured 0.5" in r2 and "no overlap" not in r2 and h1.sc_rounds == 2, "SELF_CHECK: a finish with an unmet row is refused and names only that row")
    r3 = await h1.on_final("done", 12)
    r4 = await h1.on_final("done", 15)
    check(r3 is not None and h1.sc_rounds == 3 and r4 is None and h1.sc_rounds == 3 and sum("selfcheck: round" in l for l in s1.logs) == 3,
          "SELF_CHECK: after SELF_CHECK_ROUNDS refusals the finish is accepted with the row still open (bounded)")
    s2 = BoxSession({"/out/report.md": report_md, selfcheck.PATH: sc({"checks": [met]})})
    h2 = harness.SiteHooks(s2, cl_sc)
    check(await h2.on_final("done", 5) is None and h2.sc_rounds == 0 and any("selfcheck: 1 check(s), all met" in l for l in s2.logs) and len(s2.execs) == 1 and "stat -c" in s2.execs[0],
          "SELF_CHECK: a file with every row met lets the finish through at once (one stat call for freshness)")
    s2.exec_output = f"1700000100 {selfcheck.PATH}\n1700000200 /out/report.md\n"
    r5 = await h2.on_final("done", 6)
    check(r5 is not None and "older than these deliverables" in r5 and "`/out/report.md`" in r5 and h2.sc_rounds == 1, "SELF_CHECK: a deliverable newer than the file sends the model back to re-run its check")
    s3 = BoxSession({selfcheck.PATH: sc({"checks": [unmet]})})
    h3 = harness.SiteHooks(s3, cl_sc)
    r6 = await h3.on_final("done", 5)
    check(r6 is not None and "continue nudge" in r6 and h3.sc_rounds == 0, "SELF_CHECK: a missing deliverable comes first (the continue nudge), the self-check after it")
    s4 = BoxSession({"/out/report.md": report_md, selfcheck.PATH: sc({"checks": [], "no_hard_constraints": "a narrative memo"})})
    h4 = harness.SiteHooks(s4, cl_sc)
    check(await h4.on_final("done", 5) is None and any("no hard constraint" in l for l in s4.logs), "SELF_CHECK: a task without hard constraints passes with the stated reason")

    # the turn budget: an unmet row is an open finding worth an extension
    harness.TURN_EXTEND_ROUNDS = 1
    s5 = BoxSession({"/out/report.md": report_md, selfcheck.PATH: sc({"checks": [unmet]})})
    h5 = harness.SiteHooks(s5, cl_sc)
    h5.graced = True
    extra, text5 = await h5.on_budget(160)
    s6 = BoxSession({"/out/report.md": report_md, selfcheck.PATH: sc({"checks": [met]})})
    h6 = harness.SiteHooks(s6, cl_sc)
    h6.graced = True
    extra6, text6 = await h6.on_budget(160)
    check(extra == harness.TURN_EXTEND_TURNS and "hard constraint: rows served" in (text5 or "") and (extra6, text6) == (0, None),
          f"SELF_CHECK: at the turn budget an unmet row earns the extension, a met one does not: {extra}, {extra6}")
    h7 = harness.SiteHooks(BoxSession(), cl_sc)
    note = h7.after_tools(harness.FIRST_DRAFT_TURN, None)
    harness.SELF_CHECK = False
    h8 = harness.SiteHooks(BoxSession(), cl_sc)
    check("run your self-check script" in note and "self-check" not in h8.after_tools(harness.FIRST_DRAFT_TURN, None), "SELF_CHECK: the first-draft nudge asks for the measured values, only with the switch on")
  finally:
    harness.SELF_CHECK, harness.ENG_REVIEW, selfcheck.ROUNDS, harness.TURN_EXTEND_ROUNDS, harness.FINISH_GATE = saved

  # ---- REGISTER_PASS: a second conversation over the requirements list, undone when it does not finish cleanly
  check(all(listpass.asked(x) for x in ("`constraint_register.csv`: one row each", "**Register** - what you applied", "a compliance matrix"))
        and not any(listpass.asked(x) for x in ("the slab re-registers the grid", "give the register response", "size the beam")),
        "REGISTER_PASS: runs only for a brief that asks for the list")

  class FakeAgent:
    plan = "done"

    def __init__(self, session, system, opening, hooks, max_turns=0):
      self.session, self.hooks, self.turn, self.failure = session, hooks, 3, ""

    async def run(self):
      self.session.final_message = "list only"
      if self.plan == "broken":
        self.session.files.clear()
      if self.plan == "limit":
        return ""
      await self.hooks.on_final("ok", 3)
      await self.hooks.on_final("ok", 4)
      return await self.hooks.on_final("ok", 5) or "ok"

  brief_lp = "Write /out/report.md and a compliance matrix."
  keep = (listpass.ENABLED, engine.Agent)
  try:
    engine.Agent = FakeAgent
    for on, plan, restored in ((False, "done", None), (True, "done", False), (True, "limit", True), (True, "broken", True)):
      listpass.ENABLED, FakeAgent.plan = on, plan
      sl = BoxSession({"/out/report.md": report_md})
      sl.final_message = "summary"
      before = await verify.verify(sl, cl_sc)
      n0 = len(sl.execs)
      await listpass.run(sl, cl_sc, "", brief_lp, "", before)
      tars = [c for c in sl.execs[n0:] if c.startswith("tar -x")]
      check(sl.final_message == "summary" and (bool(tars) == bool(restored)) and (on or len(sl.execs) == n0),
            f"REGISTER_PASS {'on' if on else 'off'}, {plan}: earlier files put back = {bool(tars)}, summary kept")
  finally:
    listpass.ENABLED, engine.Agent = keep

  print(f"\n{len(FAILS)} failures")
  return 1 if FAILS else 0


if __name__ == "__main__":
  sys.exit(asyncio.run(main()))
