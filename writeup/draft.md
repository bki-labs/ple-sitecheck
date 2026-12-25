# ple-sitecheck: the engineering lost the points; checking like the grader won some back

- Repo: https://github.com/bki-labs/ple-sitecheck
- Commit: 1630f69b9ca19c9c5dbc49de83107aaf906e98c5 (harness h7e: produced run R1 and the committed `artifacts/`)
- model_api: google-cloud/glm-5.2 (agent and local judge, through the competition model proxy)
- Dev score (29 tasks, one attempt each, run R1): **0.239** | $3.55 per task | median 44 min per task

**Problem and approach.** PLE tasks ask for engineering deliverables (workbooks, memos, drawings, IFC models) from a brief and a folder of project documents. On site, a *hold point* is a stage where work stops until it has been inspected. ple-sitecheck puts hold points around the kit's `custom-openai` loop: the harness, not the model, opens every deliverable and checks it before the finish.

**Headline.** R1 scored 0.239 on 29 dev tasks for $102.82. Of the 22.1 points lost, 20.1 (91%) were lost in the engineering content: rubric items missed, a hard constraint broken, clashing pipes. Only 2.0 (9%) were lost by the loop or the tooling. The post-R1 fixes that paid were checks that read the deliverable the way the grader does. They took two tasks from 0 to 1.00 and from 0 to 0.51.

## 1. Insights & Failures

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

Loop losses were small. Verify found open issues on the first check in 6 tasks and 5 were cleared before the finish. The one loop failure: on `engineers-estimate-check` the model spent 131 minutes and 1.06 M output tokens and never wrote the memo. The harness wrote a placeholder; the judge gave 0.

**Post-R1 fixes** (GLM-5.2, one attempt per cell; harness versions after h7e, not in the public commit):

| Task | R1 | Re-runs (harness) | What changed |
|:-|:-:|:-|:-|
| data-center-site-model | 0 | 0 (h_r4), **1.00** (h_r5a) | IFC schema check at verify, self-check of the brief's constraints |
| data-hall-mep-routing | 0 | 0 (h_r4), 0 (h_r5a), **0.51** (h_r5) | clash check at verify |
| data-hall-mep-routing-offset | 0 | 0 (h_r5), 0 (h_r6) | script re-run at verify; still 74 clashes |
| 7 other re-run tasks | 2.32 total | 2.47 total (last re-run) | none targeted |

The MEP routing task shows the mechanism. R1 delivered a model with 26,102 clashing pairs; the harness had no clash check and passed it. h_r4 added schema validation; h_r5a still left 250 clashes. h_r5 measures overlaps above 2 mm at verify: it reported 2 open issues at turn 152, and by turn 208 the model had 0 clashes, all rows connected and a score of 0.51.

The offset variant shows the limit. With h_r5 the script was edited after its last run and failed at grading with a `NameError`. h_r6 re-runs the script at verify; it then ran, but the grader found 74 clashes that our check reported as 0. We have not isolated why.

**Single attempts are noisy.** With no relevant change, `fire-test-validation-memo` scored 0.74, 0.45, 0.74 and 0.73, `landscape-sheet-revision` 0.69, 0.75 and 0.92, and `emergency-spillway-check` 0.62, 0.27 and 0.38. A difference under about 0.3 on one rubric task counts as zero. Only the two jumps from 0 (a gate passed, a file accepted) are clear effects.

**An idea that failed.** A cost governor (fewer turns, earlier compaction, no extension without findings) cut agent cost on 4 tasks by 26%; their score sum fell from 0.67 to 0.43. Reverted.

## Local A/B on a second model: forcing an early draft (h8 vs h9)

**Why.** Long runs reached turn 160 with deliverables missing. h9 adds *draft gates*: at 25%, 50% and 75% of the budget the harness lists every missing, empty, stub or unzipped deliverable and tells the model to write a complete first version. It also reads zip contents from the brief, re-packs stale archives, repeats the brief's method rules and compacts context at 100k tokens instead of 200k. h8 is h7e plus a check for untouched starter files. h9 is public in branch `h9`.

**Method and limits.** Not the official evaluation. Tasks ran on Kaggle CPU notebooks through our own evaluator: no container, no network isolation, 160 minutes per task (360 officially). Agent and judge were both `nvidia/nemotron-3.5-super-vl-120b-a12b`, neither a sponsored model nor the official judge. Three paired passes; scores are listed per pass.

| Task | h8 | h9 | Mean h8 | Mean h9 |
|:-|:-:|:-:|:-:|:-:|
| division-26-specifications | 0, 0, 0 | .08, .07, .12 | 0 | **.091** |
| heat-rejection-life-cycle-cost | .09, .10, 0 | .17, .23, .16 | .062 | **.188** |
| landscape-sheet-revision | .55, .94, .64 | .81, .87, .78 | .705 | .818 |
| data-hall-device-takeoff | .16, 0, .12 | .16, 0, .16 | .093 | .105 |
| cooling-water-flush-plan | .17, .20, .17 | .15, .19, .18 | .180 | .171 |
| wind-diaphragm-shear | .09, .12, .13 | 0, .13, .10 | .111 | .077 |
| roof-deck-design | .18, .18, .16 | .12, .14, .07 | **.175** | .110 |
| data-hall-mep-routing | 0, 0, 0 | 0, 0, 0 | 0 | 0 |
| **Mean, 8 tasks** | | | **.166** | **.195** |

Two tasks are left out: `data-center-site-model` scored 0 in both arms (two passes), and the judge returned no grade for h9 on `eor-review-corrections` in both passes.

**Reading.** h9 was ahead in every pass, but the margin is small. On two tasks every h9 run beat every h8 run; on `roof-deck-design` the reverse. The `landscape` gain is not safe: two later h9 runs scored 0.71 and 0.23, which puts its five-run mean (0.68) below h8. Without that task the means are 0.089 and 0.106.

**Compaction.** In one further paired pass, h9 with compaction back at 200k averaged 0.130 on 7 tasks against 0.231 at 100k; without `landscape`, 0.134 against 0.150.

**What did not help.** Two later versions added stricter IFC schema and rule checks. The site model then passed the grader's schema stage but failed on geometry; both IFC tasks stayed at 0.

## 2. Architecture & Reasoning

![Figure 1](fig1_architecture.png)

*Figure 1: architecture. Stages 1, 2 and 4 run on CPU and use no tokens.*

**Stages (h7e, the public commit).** (1) *Triage*: spreadsheets, PDFs, DXF drawings and IFC models are parsed outside the model. (2) *Checklist*: deliverable paths, sheets and columns from the brief. (3) *Work loop*: the kit's tools, context compaction, a stall nudge, archive salvage. (4) *Verify and repair*: when the model says "done", every deliverable is opened and checked (exists, parses, has the asked shape); findings go back for bounded repair rounds. (5) *Review*: one prompted check of the governing numbers. (6) At 160 turns: up to two 40-turn extensions.

**Post-R1 (not in the public commit).** Verify validates IFC files against the schema and, when the brief asks for a clash-free model, checks for overlapping solids; a script deliverable is run again; a self-check gate refuses the finish while a hard constraint the model measured is unmet (3 rounds at most).

**Walk-through: `data-hall-mep-routing`.** Rebuild a data hall from the drawing sheets and route cable tray, busway and chilled-water pipe as a clash-free IFC4 model written by a script.

| Step | Practising engineer | Agent, R1 | With the harness (h_r5) |
|:-|:-|:-|:-|
| Geometry basis | racks, containment, levels from the drawings | several rows unserved | all rows and consumers connected |
| Coordinate services | stacked zones, one service per level | 26,102 clashing pairs | 2 issues flagged at turn 152 |
| Check before issue | clash detection run on the model | trusted its own summary | 0 clashes at turn 208 |

**Where reasoning held.** Given measured findings (which pairs overlap, by how much), the model moved services, re-ran its script and reached zero clashes in 56 turns without breaking connectivity.

**Where it took shortcuts.** *Its own summary instead of a measurement*: in R1 the model reported success on 26,102 clashes. *The catalogue skipped*: on `roof-deck-design` every hard check failed because the chosen deck is not in the catalogue; the score was 0.14. *Edits after the last check*: the offset script failed on a function renamed after its last run. On one of my projects the reinforcement and prestressing drawings in use were not the current revision; catching it before the work went ahead saved a week. The edited-but-unrun script is the same fault.

**What separated passes from failures** (R1, pass = 0.5 or more):

| Grading | Tasks | Passed | Mean | Turns | $/task |
|:-|:-:|:-:|:-:|:-:|:-:|
| Rubric (LLM judge) | 14 | 3 | 0.314 | 41 | 1.61 |
| Checks (script) | 12 | 0 | 0.159 | 184 | 5.29 |
| Checks + judge | 3 | 0 | 0.212 | 188 | 5.57 |

By discipline: civil 0.309 (9 tasks), mechanical 0.246 (7), electrical 0.188 (9), structural 0.187 (4). Script-graded design tasks cost 3.3 times more and scored half as much.

## 3. Cross-Model Generalizability

No second sponsored model has an official-kit run: our compute credit ran out, which also stopped a full h_r6 re-run after 15 of 29 tasks.

- Except for the local A/B, every graded number is GLM-5.2.
- The local A/B ran the harness on nemotron, a different model family, by changing only the endpoint. Its scores are not comparable with R1 (other judge, no Docker, shorter cap).
- Both models score 0 on the IFC tasks when the harness does not check the model itself. On GLM-5.2 schema, constraint and clash checks lifted two of them; on nemotron passing the schema stage alone earned nothing.
- Three `gemini-4` models were tried on 3 tasks each through the proxy. Every agent call returned HTTP 403 (billing eligibility), so there is no score.

## 4. Efficiency & Scaling

![Figure 2](fig2_score_cost.png)

*Figure 2: left, the 29 R1 tasks, score against agent cost. Right, the 10 re-run tasks, R1 (hollow) to last re-run (filled).*

- **Budget per task (R1):** mean 156 model calls, 115 turns, 11.7 M input and 0.29 M output tokens. Median 44 min, longest 136 of the 360 allowed.
- **Where the money goes:** 96.4% of input tokens hit the cache, yet the cached prefix was the largest cost line: $45.80 of $99.93 agent cost, against $36.94 for output and $17.19 for uncached input.
- **Cost per point:** $14.81. The 12 tasks under $2 averaged 0.339; the 17 above averaged 0.169.
- **Turns, not time, bound the run.** 13 tasks reached the 160-turn budget and averaged 0.168. More turns bought little; checks bought the two large gains.

## Limitations

- One attempt per task, judged locally by GLM-5.2, not the official judge; that judge returned no grade on 10 grading attempts across 4 trials.
- The two large gains and the h8/h9 results come from harness versions outside the submitted commit; none has a full 29-task run.
- The harness adds no solver and cannot judge whether a magnitude is plausible; most lost points are in engineering content it does not check.

## 5. Reproducibility

Public commit = harness h7e; `artifacts/` was exported from it by the kit's `eval/run.py` with this `submission.yaml`. `tests/run_smoke.sh` needs no key. Numbers: `writeup/results_real.csv` via `stats_v6.py`; figures: `fig2_score_cost.py`, `fig3_failures.py`. No task-specific content.
