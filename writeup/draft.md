# ple-sitecheck: the engineering lost the points; checking like the grader won some back

- Repo: https://github.com/bki-labs/ple-sitecheck
- Commit: 1630f69b9ca19c9c5dbc49de83107aaf906e98c5 (harness h7e, the version that produced run R1 and the committed `artifacts/`)
- model_api: google-cloud/glm-5.2 (agent and local judge, through the competition model proxy)
- Dev score (29 tasks, one attempt each, run R1): **0.239** | $3.55 per task | median 44 min per task

**Headline.** On the first full run (R1) the harness scored 0.239 on 29 dev tasks for $102.82. Of the 22.1 points it lost, 20.1 (91%) were lost in the engineering content: rubric items missed, a hard constraint broken, clashing pipes. Only 2.0 points (9%) were lost by the loop or the tooling: one deliverable never written, one model file the grader could not read. The post-R1 fixes that paid were checks that read the deliverable the way the grader does. They took two tasks from 0 to 1.00 and 0 to 0.51.

On site, a *hold point* is a stage where work stops until it has been inspected. ple-sitecheck puts three around the kit's `custom-openai` loop.

![Figure 1](fig1_architecture.png)

*Figure 1: architecture. Stages 1, 2 and 4 run on CPU and use no tokens.*

**How it works (harness h7e, this commit).** (1) *Triage*: spreadsheets, PDFs, DXF drawings and IFC models are parsed outside the model. (2) *Checklist*: deliverable paths, sheets and columns from the brief. (3) *Work loop*: the kit's tools, a stall nudge and archive salvage. (4) *Verify and repair*: when the model says "done", every deliverable is opened and checked (exists, parses, has the asked shape); findings go back for bounded repair rounds. (5) *Review*: one prompted check of the governing numbers. (6) At 160 turns: up to two 40-turn extensions.

**Post-R1 changes, being evaluated in a full re-run (not in this commit).** Verify validates IFC files against the schema and its rules and, when the brief asks for a clash-free model, checks for overlapping solids; a script deliverable is run again; a `toolbox_py` tool runs model-written Python; a self-check gate refuses the finish while a hard constraint the model measured is unmet (3 rounds at most). Their effect so far is measured on 10 re-run tasks only (section 1).

![Figure 2](fig2_score_cost.png)

*Figure 2: left, the 29 R1 tasks, score against agent cost. Right, the 10 tasks re-run on later harness versions, R1 (hollow) to last re-run (filled).*

## 1. Insight & Failure Analysis

**Why small faults cost so much.** Script-graded design tasks gate most of the score on *every* hard constraint holding. One clash caps a task well below full marks.

**Where R1 lost its points** (one category per task, assigned by rule from the grader output):

| Category | Tasks | Points lost | Share |
|:-|:-:|:-:|:-:|
| Rubric items missed (judge-graded memos, reviews) | 13 | 8.6 | 39% |
| Hard constraint missed (`hard_pass_rate` = 0) | 7 | 5.6 | 25% |
| Checks partial | 5 | 3.8 | 17% |
| Hard gate: clashes (26,102 and 52,262 clashing pairs) | 2 | 2.0 | 9% |
| File rejected by the grader (IFC extraction failed) | 1 | 1.0 | 5% |
| Deliverable never written | 1 | 1.0 | 5% |

![Figure 3](fig3_failures.png)

*Figure 3: R1 points lost by discipline and failure category; numbers in bars are tasks.*

The loop guards from earlier rounds did their job, so loop losses were small. In R1, verify found open issues on the first check in 6 tasks and 5 were cleared before the finish. The stall nudge fired on 3 tasks and context compaction on 13. The one loop failure is instructive. On `engineers-estimate-check` the model spent 131 minutes and 1.06 M output tokens but never wrote the memo. The harness wrote a placeholder; the judge gave 0.

**Post-R1 fixes, before and after** (GLM-5.2, one attempt per cell; agent cost per task; harness versions after h7e, not in this commit):

| Task | R1 | Re-runs (harness) | Cost R1 -> last | What changed |
|:-|:-:|:-|:-:|:-|
| data-center-site-model | 0 | 0 (h_r4), **1.00** (h_r5a) | $7.14 -> $3.48 | IFC schema (EXPRESS) check at verify, self-check of the brief's constraints |
| data-hall-mep-routing | 0 | 0 (h_r4), 0 (h_r5a), **0.51** (h_r5) | $4.26 -> $5.70 | clash check at verify |
| landscape-sheet-revision | 0.69 | 0.75 (h_r4), **0.92** (h_r5) | $0.61 -> $0.77 | none targeted; inside the spread |
| fire-test-validation-memo | 0.74 | 0.45 (h_r4), 0.74 (h_r5) | $0.98 -> $0.79 | none |
| emergency-spillway-check | 0.62 | 0.27 (h_r4), 0.38 (h_r5) | $1.34 -> $1.00 | none; a loss |
| data-hall-mep-routing-offset | 0 | 0 (h_r5), 0 (h_r6) | $4.92 -> $6.55 | script re-run at verify; still 74 clashes |
| 4 weakest rubric/check tasks | 0.27 total | 0.43 total (h_r5) | $12.22 -> $10.66 | none targeted |

The MEP routing task shows the mechanism. R1 delivered a model with 26,102 clashing pairs and unserved rows; the harness had no clash check and passed it. h_r4 added schema validation; the model then wrote a file that broke an IFC rule (`ERR_VALIDATE`). h_r5a fixed the schema but still had 250 clashes. h_r5 measures overlaps above 2 mm at verify. It reported 2 open issues at turn 152; by turn 208 the model had 0 clashes, all rows connected and a score of 0.51.

The offset variant shows the limits. With h_r5 the script was edited after its last run and failed at grading with a `NameError` (score 0, verify ended with 2 open issues). h_r6 re-runs the script at verify. The script then ran, but the grader found 74 clashes that our check reported as 0. We have not isolated why.

**Single attempts are noisy.** `fire-test-validation-memo` scored 0.74, 0.45, 0.74 and 0.73 across four runs with no relevant change. `emergency-spillway-check` fell from 0.62 to 0.27 and 0.38. A difference under about 0.3 on one rubric task counts as zero. Only the two jumps from 0 (a gate passed, a file accepted) are clear effects.

**The judge is part of the system.** The GLM judge returned no grade (`RewardFileNotFoundError`) on 10 grading attempts across 4 trials. One trial was never graded after 4 tries. Regrades that did return agreed: 0.740 twice.

**Ideas that failed.** (1) A cost governor (fewer turns, earlier compaction, no extension without findings) cut agent cost on 4 tasks from $15.07 to $11.13 (-26%). The score sum fell from 0.67 to 0.43, mostly because `foundation-strategy` dropped from 0.29 to 0. Reverted. (2) A one-shot text draft instead of a placeholder for a missing memo: reverted before a scored run. (3) The task's own verifier client (the grader's checker, a metered call budget) is now required before the finish. In our local runs the call raised an error in R1 and in the fixed run alike, so the site-model gain came from the schema check and self-check, not from oracle feedback.

## 2. Engineering Reasoning

Walk-through: `data-hall-mep-routing`. From the drawing sheets, rebuild a data hall and route cable tray, busway and chilled-water pipe as a clash-free IFC4 model written by a script.

| Step | Practising engineer | Agent, R1 | With the harness (h_r5) |
|:-|:-|:-|:-|
| a. Which documents govern | sheets, then the brief's clearances | read sheets and wrote a script | same |
| b. Geometry basis | racks, containment, levels from the drawings | several rows unserved, cooling units unreached | all rows and consumers connected |
| c. Coordinate services | stacked zones, one service per level | 26,102 clashing pairs | 2 issues flagged at turn 152 |
| d. Check before issue | clash detection run on the model | trusted its own summary | 0 clashes at turn 208 |
| e. Cost of the route | shortest that clears | below the brief's lower bound: rows missing | above the bound |
| f. Before signing | a model the checker can open | opened | schema-valid |

**Where reasoning held.** Given measured findings (which pairs overlap, by how much), the model moved services and re-ran its own script. It reached zero clashes in 56 turns without breaking connectivity.

**Where it took shortcuts.** *Its own summary instead of a measurement*: in R1 the model reported success on a model with 26,102 clashes. *The catalogue skipped*: on `roof-deck-design` the issues register was good (94 rows filed, 2 wrong, 98% precision), but every hard check failed because the deck it chose is not in the catalogue. It cannot be ordered, so the score was 0.14. *Edits after the last check*: the offset script failed on a function renamed after its last run. On one of my projects I noticed that the reinforcement and prestressing drawings in use were not the current revision. Catching it before the work went ahead saved a week of work and the cost of the materials. The edited-but-unrun script is the same fault.

**What separated passes from failures** (R1, pass = 0.5 or more):

| Grading | Tasks | Passed | Mean | Turns | $/task |
|:-|:-:|:-:|:-:|:-:|:-:|
| Rubric (LLM judge) | 14 | 3 | 0.314 | 41 | 1.61 |
| Checks (script) | 12 | 0 | 0.159 | 184 | 5.29 |
| Checks + judge | 3 | 0 | 0.212 | 188 | 5.57 |

By discipline: civil 0.309 (9 tasks), mechanical 0.246 (7), electrical 0.188 (9), structural 0.187 (4, $5.68 per task). Script-graded design tasks cost 3.3 times more and scored half as much. The calculation itself rarely crashed. What failed was the input (a selection the catalogue does not hold) or the last step (a model not measured against the gate). So the harness spends on stages 4 and 5 and adds no solver. It cannot supply a plausibility check on magnitudes.

## 3. Cross-Model Generalizability

**TODO: gpt-oss comparison pending (15-17.12).** A `google-cloud/gpt-oss-120b` run on the same tasks will be reported here, with the harness version it used.

Evidence so far, all on GLM-5.2:

- The six harness versions h7e to h_r6 changed scores on 10 re-run tasks as listed in section 1. Two gains are clear; the rest are inside single-attempt spread.
- Three `gemini-4` models (argon, carbon, hydrogen) were tried on 3 tasks each through the proxy. Every call returned HTTP 403 ("requires an eligible paid billing account"), so there is no score to report. The harness wrote its gap notes and ended cleanly.
- The clash, schema and script checks read files, not model output, so they should transfer.

## 4. Efficiency & Scaling

- **Budget per task (R1):** mean 156 model calls (median 143), 115 turns, 11.7 M input tokens and 0.29 M output tokens. Median 44 min, longest 136 min of the 360 allowed; one attempt.
- **Where the money goes:** 96.4% of input tokens hit the cache. Even so, the cached prefix was the largest cost line: $45.80 of $99.93 agent cost, against $36.94 for output and $17.19 for uncached input. The judge cost $2.89.
- **Cost per point:** $102.82 for 6.94 points, $14.81 per scored point. The 12 tasks under $2 averaged 0.339 for $14.39 in all. The 17 above $2 averaged 0.169 for $88.44.
- **Turns, not time, bound the run.** 13 tasks reached the 160-turn budget and took 18 extensions. Every extension was granted with 77-89% of the time still left. Those 13 tasks averaged 0.168. More turns bought little; checks bought the two large gains.
- **Total spend:** $182.30 of the $215 budget over 6,217 calls (8-11 December): R1 $102.82, the cost-governor A/B $15.48, harness rounds 4-6 $56.12, the rest smoke tests and regrades.
- **Headroom:** if the 10 re-run tasks keep their last scores, the dev mean is 0.297. This mixes runs and is not a measured score (best per task: 0.305).

## Reproduce

Harness: this commit (h7e, the R1 version); `artifacts/` was exported by the kit's `eval/run.py` from it, with this `submission.yaml`. `tests/run_smoke.sh` needs no key. Numbers: `results_real.csv` via `stats_v6.py`; figures: `fig2_score_cost.py`, `fig3_failures.py`. No task-specific content.
