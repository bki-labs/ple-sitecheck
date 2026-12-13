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

"""TOOLBOX_PY: model-written Python run with the harness's own libraries.

Task containers often lack the engineering libraries a deliverable needs
(ifcopenshell, ezdxf, pymupdf); the serve container has them (requirements.txt).
The `toolbox_py` tool runs a script in a scratch directory of the serve
container, with the interpreter the harness itself runs on:

  inputs   task-container paths, copied into the scratch directory first
  code     run as a file there: time limit, memory and file-size limits, a
           scrubbed environment (no MODEL_* or key variables), output capped
  outputs  files the code wrote, copied back into the task container, and
           only under the task's output folder (`root`)

Nothing else crosses: the scratch directory mirrors the output folder, an
output path that leaves it (.., a symlink, an absolute path outside `root`)
is refused. The directory persists between calls of one task and is removed
at the end. Switches: TOOLBOX_PY (off unless "1"), TOOLBOX_TIMEOUT_SEC,
TOOLBOX_MAX_TIMEOUT_SEC, TOOLBOX_OUTPUT_CHARS, TOOLBOX_MEM_MB,
TOOLBOX_FILE_MB, TOOLBOX_DIR_MB.
"""

from __future__ import annotations

import asyncio
import contextlib
import importlib.metadata
import importlib.util
import os
import posixpath
import shutil
import signal
import sys
import tempfile
from typing import Any

ENABLED = os.environ.get("TOOLBOX_PY", "0") == "1"
TIMEOUT_SEC = int(os.environ.get("TOOLBOX_TIMEOUT_SEC", "120"))
MAX_TIMEOUT_SEC = int(os.environ.get("TOOLBOX_MAX_TIMEOUT_SEC", "600"))
OUTPUT_CHARS = int(os.environ.get("TOOLBOX_OUTPUT_CHARS", "12000"))
# the serve container has 4 GB, 1 GB of /tmp and 512 processes for everything
MEM_MB = int(os.environ.get("TOOLBOX_MEM_MB", "2048"))
FILE_MB = int(os.environ.get("TOOLBOX_FILE_MB", "64"))
DIR_MB = int(os.environ.get("TOOLBOX_DIR_MB", "300"))
MAX_PATHS = 40  # inputs or outputs of one call
MAX_INPUT_BYTES = 10 * 1024 * 1024  # what one read_file request returns
KEEP_BYTES = 400_000  # of the script's output, before the character cap

# (import name, distribution name) of what the opening message advertises
LIBRARIES = (
    ("ifcopenshell", "ifcopenshell"), ("ezdxf", "ezdxf"), ("pymupdf", "pymupdf"), ("openpyxl", "openpyxl"),
    ("docx", "python-docx"), ("numpy", "numpy"), ("shapely", "shapely"), ("scipy", "scipy"), ("pandas", "pandas"),
    ("lxml", "lxml"),
)

RULES = """
## Harness toolbox: `toolbox_py` runs Python OUTSIDE the task container, with the harness's libraries
- Libraries there: {libraries}.{lacking}
- Use it when a deliverable must be a real model, drawing or document file and the task container cannot build or \
open it. Build the file with the library (never type STEP, DXF or XML text by hand), open it again with the library \
in the same script, and print what it holds (schema, entity counts, units, geometry) before you rely on it.
- `inputs`: task-container paths copied into the toolbox's working directory before the code runs (a file under \
`{root}` keeps its path relative to that folder, any other file its bare name). `outputs`: files your code wrote, \
relative to the working directory; when the script exits with code 0 each one is copied to `{root}/<same relative \
path>` in the task container. Nothing else leaves the toolbox, and it cannot write outside `{root}`.
- The working directory persists between calls; limits per call: {timeout} s (timeout_sec up to {max_timeout}), \
{mem} MB of memory, no network. bash stays the tool for everything inside the container."""


class ToolboxError(ValueError):
  """A request the toolbox refuses (a path outside its folder, too many files)."""


def libraries() -> list[str]:
  """`name version` of every advertised library the serve interpreter can import."""
  found = []
  for module, dist in LIBRARIES:
    try:
      if importlib.util.find_spec(module) is None:
        continue
    except (ImportError, ValueError):
      continue
    try:
      found.append(f"{module} {importlib.metadata.version(dist)}")
    except importlib.metadata.PackageNotFoundError:
      found.append(module)
  return found


def lacking(tooling: str) -> list[str]:
  """Advertised libraries the tooling probe reported as missing in the task container."""
  missing: set[str] = set()
  for line in (tooling or "").splitlines():
    if line.startswith("modules missing:"):
      missing = set(line.split(":", 1)[1].split())
  # the probe imports PyMuPDF under both names
  have = {entry.split()[0] for entry in libraries()}
  return [m for m in sorted(missing) if m in have]


def rules(root: str, tooling: str = "") -> str:
  """The toolbox paragraph of the opening message."""
  gap = lacking(tooling)
  return RULES.format(
      libraries=", ".join(libraries()) or "(none found)",
      lacking=(" The task container lacks " + ", ".join(gap) + " (see the tooling probe below); the toolbox has "
               + ("it." if len(gap) == 1 else "them.")) if gap else "",
      root=root, timeout=TIMEOUT_SEC, max_timeout=MAX_TIMEOUT_SEC, mem=MEM_MB,
  )


def output_root(paths: list[str], workdir: str) -> str:
  """The task's output folder: the common folder of the deliverable paths, or the workdir."""
  dirs = []
  for p in paths:
    if not p or not p.startswith("/"):
      continue
    dirs.append(p.rstrip("/") if p.endswith("/") else posixpath.dirname(p))
  root = posixpath.commonpath(dirs) if dirs else ""
  if not root or root == "/":
    root = workdir or "/"
  return posixpath.normpath(root)


def _limits(cpu_sec: int):
  """preexec_fn: memory, file-size and CPU limits of the child (POSIX only)."""
  def apply() -> None:
    import resource  # pylint: disable=g-import-not-at-top

    for what, value in (
        (resource.RLIMIT_AS, MEM_MB * 1024 * 1024),
        (resource.RLIMIT_FSIZE, FILE_MB * 1024 * 1024),
        (resource.RLIMIT_CPU, cpu_sec),
        (resource.RLIMIT_CORE, 0),
    ):
      with contextlib.suppress(ValueError, OSError):
        resource.setrlimit(what, (value, value))
  return apply


def clean_env(home: str) -> dict[str, str]:
  """The child's environment: the interpreter's bin first on PATH, nothing of the harness's settings or keys."""
  bin_dir = os.path.dirname(os.path.abspath(sys.executable))
  return {
      "PATH": bin_dir + os.pathsep + "/usr/local/bin:/usr/bin:/bin",
      "HOME": home, "TMPDIR": os.path.join(home, ".tmp"), "LANG": "C.UTF-8", "PYTHONUNBUFFERED": "1",
      "PYTHONDONTWRITEBYTECODE": "1", "MPLBACKEND": "Agg", "OMP_NUM_THREADS": "2", "OPENBLAS_NUM_THREADS": "2",
  }


def cut(text: str, limit: int) -> str:
  if len(text) <= limit:
    return text
  head = limit * 2 // 3
  return f"{text[:head]}\n[... {len(text) - limit} characters of output cut ...]\n{text[-(limit - head):]}"


async def execute(argv: list[str], cwd: str, limit: int) -> tuple[int, bool, str]:
  """Runs `argv` in `cwd` with the toolbox's limits; returns (exit code, timed out, output).

  The child gets its own process group, which is killed at the time limit and when the caller is cancelled.
  """
  kwargs: dict[str, Any] = {}
  if os.name == "posix":
    kwargs = {"start_new_session": True, "preexec_fn": _limits(limit + 10)}
  proc = await asyncio.create_subprocess_exec(
      *argv, cwd=cwd, env=clean_env(cwd),
      stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT, **kwargs,
  )
  kept = bytearray()
  dropped = 0

  async def pump() -> None:
    nonlocal dropped
    while True:
      block = await proc.stdout.read(65536)
      if not block:
        return
      room = max(KEEP_BYTES - len(kept), 0)
      kept.extend(block[:room])
      dropped += len(block) - min(len(block), room)

  reader = asyncio.ensure_future(pump())
  timed_out = False
  try:
    await asyncio.wait_for(asyncio.shield(proc.wait()), limit)
  except asyncio.TimeoutError:
    timed_out = True
  finally:
    if proc.returncode is None:
      with contextlib.suppress(ProcessLookupError, PermissionError, AttributeError):
        if os.name == "posix":
          os.killpg(proc.pid, signal.SIGKILL)
        else:
          proc.kill()
    with contextlib.suppress(Exception):
      await asyncio.wait_for(asyncio.shield(proc.wait()), 5)
    with contextlib.suppress(Exception):
      await asyncio.wait_for(reader, 5)
    reader.cancel()
  text = kept.decode("utf-8", "replace")
  if dropped:
    text += f"\n[... {dropped} more bytes of output dropped ...]"
  return (proc.returncode if proc.returncode is not None else -9), timed_out, text.strip()


class Toolbox:
  """One task's scratch directory in the serve container and the runs inside it."""

  def __init__(self, session: Any, root: str, workdir: str = ""):
    self.session = session
    self.root = posixpath.normpath(root or "/")
    self.workdir = workdir or getattr(session, "workdir", "") or "/"
    self.dir = ""
    self.runs = 0
    self.copied: list[str] = []  # container paths written by the toolbox so far

  def _scratch(self) -> str:
    if not self.dir:
      self.dir = os.path.realpath(tempfile.mkdtemp(prefix="toolbox_"))
      os.makedirs(os.path.join(self.dir, ".tmp"), exist_ok=True)
    return self.dir

  def container_path(self, path: str) -> str:
    path = str(path or "").strip()
    if not path:
      raise ToolboxError("an empty path")
    return posixpath.normpath(path if path.startswith("/") else posixpath.join(self.workdir, path))

  def relative(self, path: str, inside_only: bool) -> str:
    """The scratch-relative name of a container path (or of a relative output name).

    A path under `root` keeps its path relative to it. Anything else is an error for an output (`inside_only`) and
    becomes its bare file name for an input.
    """
    path = str(path or "").strip()
    if not path:
      raise ToolboxError("an empty path")
    if path.startswith("/"):
      full = posixpath.normpath(path)
      if full == self.root or not full.startswith(self.root.rstrip("/") + "/"):
        if inside_only:
          raise ToolboxError(f"{path} is outside the task's output folder {self.root}")
        return posixpath.basename(full)
      rel = full[len(self.root.rstrip("/")) + 1:]
    elif inside_only:
      rel = posixpath.normpath(path)
    else:
      full = self.container_path(path)
      inside = full.startswith(self.root.rstrip("/") + "/")
      rel = full[len(self.root.rstrip("/")) + 1:] if inside else posixpath.basename(full)
    if not rel or rel == "." or rel.startswith("../") or rel == ".." or rel.startswith("/"):
      raise ToolboxError(f"{path} leaves the toolbox's working directory")
    return rel

  def local(self, rel: str) -> str:
    """The scratch path of `rel`, refused when it resolves outside the scratch directory (.., symlinks)."""
    base = self._scratch()
    full = os.path.realpath(os.path.join(base, *rel.split("/")))
    if full != base and not full.startswith(base + os.sep):
      raise ToolboxError(f"{rel} resolves outside the toolbox's working directory")
    return full

  def size(self) -> int:
    total = 0
    for folder, _, names in os.walk(self._scratch()):
      for name in names:
        with contextlib.suppress(OSError):
          total += os.lstat(os.path.join(folder, name)).st_size
    return total

  def listing(self, limit: int = 30) -> str:
    base, found = self._scratch(), []
    for folder, dirs, names in os.walk(base):
      dirs[:] = [d for d in dirs if d not in (".tmp", "__pycache__")]
      for name in names:
        full = os.path.join(folder, name)
        rel = os.path.relpath(full, base).replace(os.sep, "/")
        if rel.startswith("_toolbox_run_"):
          continue
        with contextlib.suppress(OSError):
          found.append((os.lstat(full).st_mtime, rel, os.lstat(full).st_size))
    found.sort(reverse=True)
    text = ", ".join(f"{rel} ({size} B)" for _, rel, size in found[:limit])
    return text + (f", ... {len(found) - limit} more" if len(found) > limit else "")

  async def run(self, code: str, inputs: list[str] | None = None, outputs: list[str] | None = None,
                timeout_sec: int | None = None) -> str:
    """Copies `inputs` in, runs `code`, copies `outputs` back; returns the text the model sees."""
    if not isinstance(code, str) or not code.strip():
      return "error: toolbox_py needs the Python source in `code`"
    inputs = [inputs] if isinstance(inputs, str) else list(inputs or [])
    outputs = [outputs] if isinstance(outputs, str) else list(outputs or [])
    if len(inputs) > MAX_PATHS or len(outputs) > MAX_PATHS:
      return f"error: at most {MAX_PATHS} inputs and {MAX_PATHS} outputs per call"
    try:
      wanted = [(self.relative(o, inside_only=True), o) for o in outputs]
      sources = [(self.container_path(i), self.relative(i, inside_only=False)) for i in inputs]
    except ToolboxError as exc:
      return f"error: {exc}"
    if self.size() > DIR_MB * 1024 * 1024:
      return (f"error: the toolbox's working directory holds over {DIR_MB} MB; delete files you no longer need"
              " (os.remove in a toolbox_py call) and repeat")
    notes = []
    for src, rel in sources:
      try:
        result = await self.session.read_result(src)
      except Exception as exc:  # pylint: disable=broad-exception-caught
        if type(exc).__name__ == "Cancelled":
          raise
        return f"error: input {src}: {exc}"
      if not result.get("ok"):
        return f"error: input {src}: {result.get('error') or 'cannot be read'}"
      if result.get("truncated"):
        return f"error: input {src} is {result.get('size')} bytes, over the {MAX_INPUT_BYTES} a read returns"
      import base64  # pylint: disable=g-import-not-at-top
      data = base64.b64decode(result.get("content_b64") or "")
      try:
        target = self.local(rel)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "wb") as fh:
          fh.write(data)
      except (OSError, ToolboxError) as exc:
        return f"error: input {src}: {exc}"
      notes.append(f"{rel} ({len(data)} B)")
    self.runs += 1
    script = os.path.join(self._scratch(), f"_toolbox_run_{self.runs}.py")
    with open(script, "w", encoding="utf-8") as fh:
      fh.write(code)
    limit = max(1, min(int(timeout_sec or TIMEOUT_SEC), MAX_TIMEOUT_SEC))
    code_exit, timed_out, text = await self._execute(script, limit)
    with contextlib.suppress(OSError):
      os.remove(script)
    await self.session.log(
        f"toolbox_py: exit {code_exit}{' (timed out)' if timed_out else ''}, {len(inputs)} input(s),"
        f" {len(outputs)} output(s) asked, {len(text)} chars of output"
    )
    lines = [f"exit code {code_exit}" + (f" (timed out after {limit} s)" if timed_out else ""),
             cut(text, OUTPUT_CHARS) or "(no output)"]
    if notes:
      lines.append("[toolbox: inputs copied in: " + ", ".join(notes) + "]")
    if wanted and code_exit != 0:
      lines.append("[toolbox: the script failed, so no output was copied to the task container]")
    elif wanted:
      lines += await self._deliver(wanted)
    files = self.listing()
    if files:
      lines.append(f"[toolbox: working directory holds: {files}]")
    return "\n".join(lines)

  async def _execute(self, script: str, limit: int) -> tuple[int, bool, str]:
    return await execute([sys.executable, "-B", script], self._scratch(), limit)

  async def _deliver(self, wanted: list[tuple[str, str]]) -> list[str]:
    """Copies each wanted file from the scratch directory to `root`/rel in the task container."""
    lines = []
    for rel, asked in wanted:
      try:
        source = self.local(rel)
      except ToolboxError as exc:
        lines.append(f"[toolbox: NOT copied: {asked}: {exc}]")
        continue
      if not os.path.isfile(source):
        lines.append(f"[toolbox: NOT copied: {asked}: the script wrote no file named {rel} in the working directory]")
        continue
      size = os.path.getsize(source)
      if size > FILE_MB * 1024 * 1024:
        lines.append(f"[toolbox: NOT copied: {asked}: {size} bytes, over the {FILE_MB} MB limit]")
        continue
      with open(source, "rb") as fh:
        data = fh.read()
      target = posixpath.join(self.root, rel)
      try:
        written = await self.session.write_file(target, data)
      except Exception as exc:  # pylint: disable=broad-exception-caught
        if type(exc).__name__ == "Cancelled":
          raise
        lines.append(f"[toolbox: NOT copied: {asked}: {exc}]")
        continue
      self.copied.append(target)
      lines.append(f"[toolbox: copied to the task container: {target} ({written if written else size} bytes)]")
    return lines

  def close(self) -> None:
    """Removes the scratch directory (end of the task)."""
    if self.dir:
      shutil.rmtree(self.dir, ignore_errors=True)
      self.dir = ""
