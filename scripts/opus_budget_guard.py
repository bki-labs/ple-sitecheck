#!/usr/bin/env python3
# Copyright 2026 ple-sitecheck authors
# Licensed under the Apache License, Version 2.0; see LICENSE.

"""Hard dollar stop for a paid run (standard library only).

The harness runs inside the kit's serve container, so a run-wide stop cannot
read its files. Every model call of a run does pass through the kit's LiteLLM
proxy on the host, and that is where this guard sits. Two parts:

1. A LiteLLM callback (`opus_budget_guard.instance`). Copy this file next to the
   proxy's `config.yaml` and add it to `litellm_settings.callbacks`
   (`scripts/final_run.sh` does both when BUDGET_MAX_USD is set). After every
   successful call it appends one JSON line to the ledger (tokens and dollars,
   never message content). Before every call it adds the ledger up, and once the
   total has reached BUDGET_MAX_USD it refuses the call with HTTP 400. The
   harness treats a refused request as the end of the model loop: it verifies the
   files on disk and writes its summary without another model call, so the run
   ends in minutes and costs nothing more than the calls already in flight.

2. A command line for the ledger:
     opus_budget_guard.py status --ledger FILE [--max-usd X]
     opus_budget_guard.py watch  --ledger FILE --max-usd X [--kill-pgid N]
         [--stop-file F] [--interval 15]
   `watch` exits 3 once the total passes X, after touching --stop-file and
   sending SIGTERM (then SIGKILL) to the process group --kill-pgid, if given:
   the belt to the callback's braces, for a run started with `setsid`.

Environment of the callback:
  BUDGET_MAX_USD     the stop, in US dollars (unset or 0: only the ledger is kept)
  BUDGET_LEDGER      the ledger file (default ./budget_ledger.jsonl)
  BUDGET_MODELS      comma-separated substrings; only calls to matching models
                     are refused (default: every model). All calls are counted.
  PRICE_PER_MTOK     "input,cache_read,cache_write,output" dollars per million
                     tokens for Claude (default 4,0.2,5,20: Claude Opus 5.5)
  BUDGET_OTHER_PRICE the same four for every other model (default 1,0.1,1,4: a
                     ceiling for the kit's Gemini judge, not a price list)

What it cannot see: a call the client gave up on (a timeout) is billed by the
provider for what was generated, and LiteLLM reports no usage for it. The
engine's own stop (TASK_BUDGET_USD, per task) has the same blind spot; the
provider's billing report stays the last word.
"""

from __future__ import annotations

import argparse
import json
import os
import signal
import sys
import time
from typing import Any

CLAUDE_PRICES = (4.0, 0.2, 5.0, 20.0)
OTHER_PRICES = (1.0, 0.1, 1.0, 4.0)


def _prices(text: str | None, default: tuple[float, ...]) -> tuple[float, ...]:
  try:
    values = tuple(float(x) for x in (text or "").split(","))
  except ValueError:
    values = ()
  return values if len(values) == 4 else default


def prices_for(model: str) -> tuple[float, ...]:
  """The four prices (input, cache read, cache write, output) of `model`."""
  if "claude" in (model or "").lower():
    return _prices(os.environ.get("PRICE_PER_MTOK"), CLAUDE_PRICES)
  return _prices(os.environ.get("BUDGET_OTHER_PRICE"), OTHER_PRICES)


def _field(obj: Any, name: str) -> Any:
  if isinstance(obj, dict):
    return obj.get(name)
  return getattr(obj, name, None)


def _count(*values: Any) -> int:
  for v in values:
    if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0:
      return int(v)
  return 0


def tokens(usage: Any) -> dict[str, int]:
  """Splits a usage object or dict into plain input, cache read/write, output.

  Understands Chat Completions usage as LiteLLM reports it (`prompt_tokens`
  holds the whole prompt, cache reads and writes included) and Anthropic
  Messages usage (`input_tokens` holds only the uncached, unwritten part).
  """
  details = _field(usage, "prompt_tokens_details")
  read = _count(
      _field(usage, "cache_read_input_tokens"), _field(details, "cached_tokens")
  )
  write = _count(
      _field(usage, "cache_creation_input_tokens"),
      _field(details, "cache_creation_tokens"),
  )
  if _field(usage, "prompt_tokens") is not None:
    prompt = _count(_field(usage, "prompt_tokens"))
    read = min(read, prompt)
    write = min(write, prompt - read)
    plain = prompt - read - write
  else:
    plain = _count(_field(usage, "input_tokens"))
  out = _count(_field(usage, "completion_tokens"), _field(usage, "output_tokens"))
  return {"input": plain, "cache_read": read, "cache_write": write, "output": out}


def cost(usage: Any, model: str = "claude") -> float:
  """Dollars one call cost, from its usage and the prices of `model`."""
  t = tokens(usage)
  p_in, p_read, p_write, p_out = prices_for(model)
  return (
      t["input"] * p_in
      + t["cache_read"] * p_read
      + t["cache_write"] * p_write
      + t["output"] * p_out
  ) / 1e6


def entry(model: str, usage: Any) -> dict[str, Any]:
  """The ledger line of one call."""
  return {
      "t": time.strftime("%Y-%m-%dT%H:%M:%S"),
      "model": model,
      **tokens(usage),
      "usd": round(cost(usage, model), 6),
  }


def append(path: str, line: dict[str, Any]) -> None:
  """Adds one line to the ledger (O_APPEND: whole lines, also across workers)."""
  data = (json.dumps(line) + "\n").encode()
  fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
  try:
    os.write(fd, data)
  finally:
    os.close(fd)


def total(path: str) -> tuple[float, int]:
  """Returns (dollars, calls) of the ledger; a missing ledger is (0.0, 0)."""
  usd, calls = 0.0, 0
  try:
    with open(path, encoding="utf-8") as fh:
      for raw in fh:
        try:
          usd += float(json.loads(raw).get("usd") or 0)
          calls += 1
        except (ValueError, AttributeError, TypeError):
          continue  # a torn or foreign line
  except FileNotFoundError:
    pass
  return usd, calls


class Tally:
  """The ledger's running total, reading only what was appended since."""

  def __init__(self, path: str):
    self.path, self.offset, self.usd, self.calls = path, 0, 0.0, 0

  def read(self) -> float:
    try:
      size = os.path.getsize(self.path)
    except FileNotFoundError:  # no call yet, or the ledger was removed: a new run
      self.offset, self.usd, self.calls = 0, 0.0, 0
      return 0.0
    except OSError:
      return self.usd
    if size < self.offset:  # the ledger was replaced
      self.offset, self.usd, self.calls = 0, 0.0, 0
    with open(self.path, "rb") as fh:
      fh.seek(self.offset)
      chunk = fh.read()
    end = chunk.rfind(b"\n") + 1  # a line still being written waits
    for raw in chunk[:end].splitlines():
      try:
        self.usd += float(json.loads(raw).get("usd") or 0)
        self.calls += 1
      except (ValueError, AttributeError, TypeError):
        continue
    self.offset += end
    return self.usd


def refused(model: str, spent_usd: float, max_usd: float, only: str = "") -> str:
  """The refusal for a call past the budget, or "" to let the call through."""
  if max_usd <= 0 or spent_usd < max_usd:
    return ""
  wanted = [m.strip().lower() for m in only.split(",") if m.strip()]
  if wanted and not any(m in (model or "").lower() for m in wanted):
    return ""
  return (
      f"budget guard: this run has spent ${spent_usd:.2f} of its ${max_usd:.2f}"
      " budget; no further model call is served"
  )


def ledger_path() -> str:
  return os.environ.get("BUDGET_LEDGER") or "budget_ledger.jsonl"


def max_usd() -> float:
  try:
    return float(os.environ.get("BUDGET_MAX_USD") or 0)
  except ValueError:
    return 0.0


try:  # the callback exists only inside LiteLLM's process
  from litellm.integrations import custom_logger as _custom_logger

  _Base = _custom_logger.CustomLogger
except Exception:  # pylint: disable=broad-exception-caught
  _Base = object


class BudgetGuard(_Base):
  """LiteLLM callback: keeps the ledger and refuses calls past BUDGET_MAX_USD."""

  def __init__(self) -> None:
    if _Base is not object:
      super().__init__()
    self.tally = Tally(ledger_path())

  async def async_pre_call_hook(
      self, user_api_key_dict: Any, cache: Any, data: dict[str, Any], call_type: str
  ) -> dict[str, Any]:
    del user_api_key_dict, cache, call_type  # Unused.
    why = refused(
        str(data.get("model") or ""),
        self.tally.read(),
        max_usd(),
        os.environ.get("BUDGET_MODELS", ""),
    )
    if why:
      from fastapi import HTTPException  # pylint: disable=g-import-not-at-top

      print(why, file=sys.stderr, flush=True)
      # 400, not 429: a harness waits out a rate limit, and must not wait here
      raise HTTPException(status_code=400, detail={"error": why})
    return data

  async def async_log_success_event(
      self, kwargs: dict[str, Any], response_obj: Any, start_time: Any, end_time: Any
  ) -> None:
    del start_time, end_time  # Unused.
    try:
      response = kwargs.get("complete_streaming_response") or response_obj
      usage = _field(response, "usage")
      if usage is None:
        return
      model = str(kwargs.get("model") or _field(response, "model") or "")
      append(self.tally.path, entry(model, usage))
    except Exception as exc:  # pylint: disable=broad-exception-caught
      # the guard must never fail a model call that already succeeded
      print(f"budget guard: ledger write failed: {exc}", file=sys.stderr, flush=True)


instance = BudgetGuard()


def stop(pgid: int | None, stop_file: str | None, grace: float = 20.0) -> None:
  """Touches `stop_file` and ends the process group `pgid` (TERM, then KILL)."""
  if stop_file:
    with open(stop_file, "a", encoding="utf-8"):
      pass
  if not pgid:
    return
  if pgid == os.getpgid(0):
    print("budget guard: refusing to kill my own process group", file=sys.stderr)
    return
  for sig, wait in ((signal.SIGTERM, grace), (signal.SIGKILL, 0.0)):
    try:
      os.killpg(pgid, sig)
    except ProcessLookupError:
      return
    time.sleep(wait)


def main(argv: list[str] | None = None) -> int:
  ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
  sub = ap.add_subparsers(dest="cmd", required=True)
  for name in ("status", "watch"):
    p = sub.add_parser(name)
    p.add_argument("--ledger", default=ledger_path())
    p.add_argument("--max-usd", type=float, default=max_usd(), required=name == "watch" and not max_usd())
  w = sub.choices["watch"]
  w.add_argument("--kill-pgid", type=int, default=0)
  w.add_argument("--stop-file", default="")
  w.add_argument("--interval", type=float, default=15.0)
  args = ap.parse_args(argv)
  if args.cmd == "status":
    usd, calls = total(args.ledger)
    over = args.max_usd > 0 and usd >= args.max_usd
    print(f"${usd:.2f} in {calls} calls" + (f" of ${args.max_usd:.2f}" if args.max_usd else "") + (" (OVER)" if over else ""))
    return 3 if over else 0
  tally = Tally(args.ledger)
  while True:
    usd = tally.read()
    if usd >= args.max_usd:
      print(f"budget guard: ${usd:.2f} >= ${args.max_usd:.2f} after {tally.calls} calls; stopping the run", flush=True)
      stop(args.kill_pgid or None, args.stop_file or None)
      return 3
    time.sleep(args.interval)


if __name__ == "__main__":
  sys.exit(main())
