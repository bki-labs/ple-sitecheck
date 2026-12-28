# ple-sitecheck

A verifier-in-the-loop agent harness for the
[Physical-Engineering's Last Exam (PLE)](https://ple-bench.com) benchmark,
built for the Google "Agent Harness on PLE" competition.

PLE tasks ask an agent to produce professional engineering deliverables
(workbooks, memos, drawings, models, archives) from a brief and a folder of
project documents. ple-sitecheck wraps a plain OpenAI-compatible tool-calling
loop with the habits of a checking engineer on site: inventory the documents
first, parse what the brief asks for, write early, then open every
deliverable again and check it before signing. The checks cost CPU, not
tokens, and any sponsored model drops in through one line of
`submission.yaml`.

## What it does

Six stages per task; three of them never call the model:

1. **Triage** (no tokens): lists the workspace, probes the task container's
   tooling, parses workbooks, documents, PDFs, drawings and models in the
   serve container and hands the model a compact inventory.
2. **Checklist**: deliverable paths, archive members, sheet/column names and
   drawing layers parsed from the brief by regex, refined by one cheap model
   call.
3. **Work loop**: the kit's streaming loop with a stable, cacheable prefix,
   retries that wait out rate limits within the task's time budget, context
   compaction, turn/time nudges, a stall nudge and bounded turn extensions.
4. **Verify and repair** (no tokens): when the model answers without a tool
   call, every deliverable is opened: exists, parses, has the asked shape, no
   formula cells without cached values, no template placeholders. Optional
   switches add provenance (designations must occur in the input documents),
   substance, value-sanity and layer-by-entities checks. Findings go back as a
   to-do list for bounded repair rounds.
5. **Review round**: one prompted self-check of the governing numbers, units
   and the clause each came from.
6. **Final message**: the model's structured summary plus the harness's own
   list of files it opened and parsed.

Every behaviour beyond the base loop sits behind an environment switch that
defaults to off, so variants can be A/B tested. `DESIGN.md` documents the
switches, the failure modes each targets and the ablation plan.

## Repository layout

| Path | Purpose |
|---|---|
| `submission.yaml` | Model, install and serve commands, harness switches under `env` |
| `serve.py` | WebSocket entry point (serve protocol v1) |
| `harness.py` | Orchestration: triage, checklist, work loop, verification, review, summary |
| `engine.py` | Model loop (adapted from the kit's `custom-openai` sample) |
| `triage.py`, `checklist.py`, `verify.py`, `parsers.py`, `ple_io.py` | The token-free layers and the file parsers/writers |
| `taskbridge.py` | The competition protocol (unchanged copy from the kit) |
| `tests/` | Unit regressions, mock model, fake evaluator, smoke script |
| `scripts/`, `.github/workflows/` | Dev-run automation (GitHub Actions, Codespaces), the paid-run launcher `final_run.sh` with its dollar guard `opus_budget_guard.py`, a judge alias proxy and an API mock for free dev runs |
| `artifacts/` | The dev-set artifacts exported by the kit's `eval/run.py` from this harness (see Results) |
| `writeup/` | Stage-1 write-up draft, figures, the per-trial results table and the scripts that compute the numbers and draw the figures |
| `DESIGN.md` | Architecture, failure model, switches, ablation plan, run commands |

## Running it

### Unit regressions (no model, no key, no Docker)

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt   # Windows: .venv/Scripts/python.exe
.venv/bin/python tests/test_units.py
tests/run_smoke.sh            # Linux/macOS: mock end-to-end scenarios; SKIP_CHECKLIST=1 without a template clone
```

### With the official kit

The harness runs under the competition kit,
[google-research/ple](https://github.com/google-research/ple) (Apache-2.0),
which needs Docker on an x86-64 machine, `uv`, Harbor, access to the gated
PLE dataset on Hugging Face (`HF_TOKEN`) and a model endpoint.

```bash
git clone https://github.com/google-research/ple kit-src
git clone https://github.com/bki-labs/ple-sitecheck harness
cd kit-src
# local.env: HF_TOKEN=... plus the model/judge variables described in the kit's docs
uv run python -m kit check ../harness --env-file local.env
uv run python eval/run.py ../harness --env-file local.env          # dev-set run, writes ../harness/artifacts/
```

For a local run on an OpenAI-compatible endpoint that is not a sponsored
model, set `model_api: openai-compatible/<name>` and `model_base_url` in
`submission.yaml` (revert before committing; see `DESIGN.md` section 5 and
`scripts/cs_run.sh`).

## Results

| Model | Dev-set score | $/task | Notes |
|---|---|---|---|
| `google-cloud/claude-opus-5-5` (submitted, harness h13) | not measured | not measured | no official-kit run; local test of the model on 8 tasks in the write-up |
| `google-cloud/glm-5.2` (harness h7e, commit `1630f69`) | 0.239 (29 tasks, one attempt each) | 3.55 | run R1, local judge GLM-5.2 |

Scores come from the kit's `eval/run.py` on the public dev set with GLM-5.2
as the local judge (the official judge is Claude Opus 5.5); the organisers
re-score the artifacts with the official judge.

The committed `artifacts/` folder holds only what `eval/run.py` exported
(deliverables, final messages, trajectories, `manifest.json`). It was produced
by an earlier version, harness h7e (commit `1630f69`) on GLM-5.2: run R1 on
8-10 December 2026 (25 tasks; one grading retried with `eval/run.py
--regrade`) plus a run of the 4 tasks whose task images had not finished
building during R1. `writeup/results_real.csv` lists every graded trial.

## Harness h13 (this commit)

h13 is h7e plus the changes made after run R1: IFC schema and clash checks, a
script re-run at verify, a self-check gate on the brief's hard constraints,
draft gates at 25%, 50% and 75% of the budget, zip-member checks and
re-packing, a gate on untouched starter files, and repeated method rules from
the brief. Each has a switch in `submission.yaml`; `"0"` turns it off. New in
h13: a register pass (`REGISTER_PASS`, `listpass.py`). When the brief asks for a
list of requirements, a second conversation with a fresh context rebuilds it,
one requirement per row, and the earlier files are put back if it does not
finish cleanly. h13
passes `kit check --cancel-test` with a local simulator of the Opus 5.5 API
rules (`scripts/opus_mock.py`); the harness loop has not run on the real model.

## Changes in 0.2.0

- Loop: stall nudge, bounded turn extensions, salvage of archive
  deliverables (`STALL_NUDGE`, `TURN_EXTEND_*`, `ARCHIVE_SALVAGE`, DESIGN.md
  section 14); request parameters accepted by Claude Opus 5.5, compaction
  that keeps thinking blocks valid, optional per-task dollar stop
  (`TASK_BUDGET_USD`).
- Verify: the CRLF DXF parser fix; provenance, value-sanity, readback and
  layer-by-entities checks as switches (variants C and D, DESIGN.md
  sections 12-13; off in this `submission.yaml`).
- Dev-set `artifacts/`, write-up results and scripts added.

A full re-run with some of the post-R1 changes stopped after 15 of 29 tasks
when the compute credit ran out, so they have no full dev-set score. The
write-up reports the partial results.

## Data terms

The PLE dataset is gated and its terms forbid redistribution and any training
on task data. This repository contains no task briefs, inputs, templates,
rubrics, expected answers or task-derived names; test fixtures are synthetic
and dev tasks are referred to only by their public task IDs. See
`CONTRIBUTING.md`.

## Citation

```bibtex
@software{bkilabs2026plesitecheck,
  author  = {{BKI Labs}},
  title   = {ple-sitecheck: a verifier-in-the-loop agent harness for engineering deliverables},
  year    = {2026},
  url     = {https://github.com/bki-labs/ple-sitecheck}
}
```

A machine-readable version is in `CITATION.cff`.

## Licence

Apache License 2.0 (`LICENSE`). `engine.py` and `taskbridge.py` are adapted
from or copied unchanged from the PLE kit, Copyright 2026 Google LLC,
Apache-2.0; see `NOTICE`.
