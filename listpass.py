"""REGISTER_PASS: a last pass with a fresh context over the list of requirements.

Many briefs ask for a constraint register, compliance matrix or requirements sheet next to the design. The model that
made the design writes that list from memory at the end: rows get merged, values summarised, easily met limits left
out. This pass opens a new conversation that sees the brief and the finished files, reads the sources again and rebuilds
the list, one requirement per row. The deliverables are saved before the pass and put back if they are worse after it.
"""

from __future__ import annotations

import os
import re
import shlex
from typing import Any

import engine
import taskbridge
import verify

ENABLED = os.environ.get("REGISTER_PASS", "0") == "1"
MAX_TURNS = int(os.environ.get("REGISTER_PASS_TURNS", "80"))
MIN_MINUTES = float(os.environ.get("REGISTER_PASS_MINUTES", "40"))
BACKUP = "/tmp/.ple_before_register.tgz"

_ASKED = re.compile(
    r"\b(?:constraints?|requirements?|compliance|criteria|clause)[ _-]+(?:register|matrix|sheet|list|schedule|log|table)\b"
    r"|\bregister\.(?:xlsx|csv|json|md|docx|pdf)\b|\*\*register\*\*|`register`|\bregister of (?:the )?(?:constraints|requirements)", re.I)

PROMPT = """The work for the brief below is already finished and is in the workspace. Your job is one part of it only: \
the list of requirements (constraint register, compliance matrix, requirements sheet). Rebuild that list so that a reader \
can look up every requirement on its own, and change nothing else in the deliverables except text that must agree with \
the list. If the work has no such list, change nothing and say so.
1. Find in the brief what the list must contain: file, sheet, columns, identifiers, how to cite a source, limits per row, \
what is said about wrong rows. The brief wins over everything below.
2. Read EVERY source document in full (drawings, tables, notes, appendices, letters, catalogues). Note every sentence, \
cell or note that sets a limit, a permitted or forbidden choice, a required value, method, factor, rule, price or rate \
for this work, including general ones and ones that are easily met.
3. Write the list with these rules:
   - one row = one requirement = one document = one clause. Split merged rows.
   - document: number and title of the document in force, with its revision. Never a superseded one.
   - clause: the exact number printed in that document at the lowest level, or the exact label of the table, row, note \
or grid mark if it has no number. If the row cites a published standard, write its designation in the clause cell too: \
"<standard and edition> <clause number>".
   - value: the number and unit that the clause itself states or that follows from it for this work, written out. No \
"see table", no ranges of names, no summary. A factor in a formula is a value. For a rule in words, state the rule.
   - if a project document takes the requirement from a standard, or two documents state it, one row for each source.
   - if a table has several values you use, one row per value used, with the row label of the table.
4. Check each row against the source text again. Delete rows you cannot prove. Save the list in the required format, \
repackage exactly as before, and open the result again to be sure it reads.
Answer with a short summary and no tool call."""


def asked(text: str) -> bool:
  """Whether the brief asks for a list of requirements."""
  return bool(_ASKED.search(text or ""))


class ListHooks(engine.Hooks):
  """Only the file check: no review, draft or self-check rounds in this pass."""

  def __init__(self, session: taskbridge.Session, cl: Any):
    self.session, self.cl, self.repairs = session, cl, 0
    self.ended = False  # the model finished by itself, not at a time, turn or cost limit

  async def on_final(self, text: str, turn: int) -> str | None:
    report = await verify.verify(self.session, self.cl)
    if report.issues and self.repairs < 2:
      self.repairs += 1
      return "The files do not pass the check yet:\n" + "\n".join(f"- {i}" for i in report.issues[:12])
    self.ended = True
    return None


async def run(session: taskbridge.Session, cl: Any, system: str, instruction: str, brief: str, before: Any) -> Any:
  """Runs the pass; returns the report of the files as they are left (`before` when nothing changed)."""
  if not ENABLED or before is None or not before.ok or not asked(instruction + "\n" + brief):
    return before
  left = session.time_left()
  if (left is not None and left < MIN_MINUTES * 60) or engine.over_budget(session):
    await session.log("register pass: skipped, not enough time or budget left")
    return before
  paths = " ".join(shlex.quote(d.path) for d in cl.deliverables)
  if not paths or (await session.exec(f"tar -czPf {BACKUP} {paths} && tar -tzPf {BACKUP} >/dev/null", 300)).get("exit_code") != 0:
    await session.log("register pass: skipped, the deliverables could not be saved first")
    return before
  message = session.final_message
  hooks = ListHooks(session, cl)
  agent = engine.Agent(session, system, [
      {"role": "user", "content": PROMPT + "\n\n===== BRIEF =====\n" + instruction},
      *([{"role": "user", "content": brief}] if brief else []),
  ], hooks, max_turns=MAX_TURNS)
  failure = ""
  try:
    await agent.run()
    failure = agent.failure or ("" if hooks.ended else "a time or turn limit ended it")
  except (taskbridge.TaskError, RuntimeError, ValueError) as exc:
    failure = f"{type(exc).__name__}: {exc}"
  finally:
    session.final_message = message
  after = await verify.verify(session, cl)
  if failure or len(after.issues) > len(before.issues) or len(after.ok) < len(before.ok):
    # a half-written list is worse than the first one
    await session.exec(f"tar -xzPf {BACKUP}", 300)
    after = await verify.verify(session, cl)
    await session.log(f"register pass: put the earlier files back ({(failure or 'new findings')[:200]})")
  else:
    await session.log(f"register pass: done in {agent.turn} turns")
  return after
