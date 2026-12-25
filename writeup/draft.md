- Repo: https://github.com/bki-labs/ple-sitecheck
- Commit: see the Kaggle Writeup (harness h12)
- model_api: google-cloud/claude-opus-5-5
- `artifacts/` and every dev score below: harness h7e (commit 1630f69b9ca19c9c5dbc49de83107aaf906e98c5) on google-cloud/glm-5.2, GLM-5.2 also as local judge. **h12 has no dev-set score, and we have not run it on the real Opus 5.5.**
- Dev score (h7e, GLM-5.2; 29 tasks, one attempt each, run R1): **0.239** | $3.55 per task | median 44 min per task
 
**Problem and approach.** PLE tasks ask for engineering deliverables (workbooks, memos, drawings, IFC models) from a brief and a folder of project documents. On site, a *hold point* is a stage where work stops until it has been inspected. ple-sitecheck puts hold points around the kit's `custom-openai` loop: the harness, not the model, opens every deliverable and checks it before the finish.
 
**Headline.** R1 scored 0.239 on 29 dev tasks for $102.82. Of the 22.1 points lost, 20.1 (91%) were lost in the engineering content: rubric items missed, a hard constraint broken, clashing pipes. Only 2.0 (9%) were lost by the loop or the tooling. The post-R1 fixes that paid were checks that read the deliverable the way the grader does. They took two tasks from 0 to 1.00 and from 0 to 0.51.
 
## 1. Insights & Failures
 
**Why small faults cost so much.** Script-graded design tasks gate most of the score on *every* hard constraint holding. One clash caps a task well below full marks.
 
**Where R1 lost its points** (one category per task, assigned by rule from the grader output):
 
<table><thead><tr><th>Category</th><th>Tasks</th><th>Points lost</th><th>Share</th></tr></thead><tbody><tr><td>Rubric items missed (judge-graded memos, reviews)</td><td>13</td><td>8.6</td><td>39%</td></tr><tr><td>Hard constraint missed (<code>hard_pass_rate</code> = 0)</td><td>7</td><td>5.6</td><td>25%</td></tr><tr><td>Checks partial</td><td>5</td><td>3.8</td><td>17%</td></tr><tr><td>Hard gate: clashes (26,102 and 52,262 clashing pairs)</td><td>2</td><td>2.0</td><td>9%</td></tr><tr><td>File rejected by the grader (IFC extraction failed)</td><td>1</td><td>1.0</td><td>5%</td></tr><tr><td>Deliverable never written</td><td>1</td><td>1.0</td><td>5%</td></tr></tbody></table>
 
![Figure 3](https://raw.githubusercontent.com/bki-labs/ple-sitecheck/1630f69b9ca19c9c5dbc49de83107aaf906e98c5/writeup/fig3_failures.png)
 
*Figure 3: R1 points lost by discipline and failure category; numbers in bars are tasks.*
 
Loop losses were small. Verify found open issues on the first check in 6 tasks and 5 were cleared before the finish. The one loop failure: on `engineers-estimate-check` the model spent 131 minutes and 1.06 M output tokens and never wrote the memo. The harness wrote a placeholder; the judge gave 0.
 
**Post-R1 fixes** (GLM-5.2, one attempt per cell; harness versions between h7e and h12):
 
<table><thead><tr><th>Task</th><th>R1</th><th>Re-runs (harness)</th><th>What changed</th></tr></thead><tbody><tr><td>data-center-site-model</td><td>0</td><td>0 (h_r4), <b>1.00</b> (h_r5a)</td><td>IFC schema check at verify, self-check of the brief's constraints</td></tr><tr><td>data-hall-mep-routing</td><td>0</td><td>0 (h_r4), 0 (h_r5a), <b>0.51</b> (h_r5)</td><td>clash check at verify</td></tr><tr><td>data-hall-mep-routing-offset</td><td>0</td><td>0 (h_r5), 0 (h_r6)</td><td>script re-run at verify; still 74 clashes</td></tr><tr><td>7 other re-run tasks</td><td>2.32 total</td><td>2.47 total (last re-run)</td><td>none targeted</td></tr></tbody></table>
 
The MEP routing task shows the mechanism. R1 delivered a model with 26,102 clashing pairs; the harness had no clash check and passed it. h_r4 added schema validation; h_r5a still left 250 clashes. h_r5 measures overlaps above 2 mm at verify: it reported 2 open issues at turn 152, and by turn 208 the model had 0 clashes, all rows connected and a score of 0.51.
 
The offset variant shows the limit. With h_r5 the script was edited after its last run and failed at grading with a `NameError`. h_r6 re-runs the script at verify; it then ran, but the grader found 74 clashes that our check reported as 0. We have not isolated why.
 
**Single attempts are noisy.** With no relevant change, `fire-test-validation-memo` scored 0.74, 0.45, 0.74 and 0.73, `landscape-sheet-revision` 0.69, 0.75 and 0.92, and `emergency-spillway-check` 0.62, 0.27 and 0.38. A difference under about 0.3 on one rubric task counts as zero. Only the two jumps from 0 (a gate passed, a file accepted) are clear effects.
 
**An idea that failed.** A cost governor (fewer turns, earlier compaction, no extension without findings) cut agent cost on 4 tasks by 26%; their score sum fell from 0.67 to 0.43. Reverted.
 
## 2. Architecture & Reasoning
 
![Figure 1](https://raw.githubusercontent.com/bki-labs/ple-sitecheck/1630f69b9ca19c9c5dbc49de83107aaf906e98c5/writeup/fig1_architecture.png)
 
*Figure 1: architecture. Stages 1, 2 and 4 run on CPU and use no tokens.*
 
**Stages (h7e, which produced R1).** (1) *Triage*: spreadsheets, PDFs, DXF drawings and IFC models are parsed outside the model. (2) *Checklist*: deliverable paths, sheets and columns from the brief. (3) *Work loop*: the kit's tools, context compaction, a stall nudge, archive salvage. (4) *Verify and repair*: when the model says "done", every deliverable is opened and checked (exists, parses, has the asked shape); findings go back for bounded repair rounds. (5) *Review*: one prompted check of the governing numbers. (6) At 160 turns: up to two 40-turn extensions.
 
**Added since R1 (all in h12, the submitted commit).** Verify validates IFC files against the schema and, when the brief asks for a clash-free model, checks for overlapping solids; a script deliverable is run again; a self-check gate refuses the finish while a hard constraint the model measured is unmet (3 rounds at most). *Draft gates* at 25%, 50% and 75% of the turn or time budget list every deliverable that is missing, empty, still a starter stub or not packed, and ask for a complete first version. Stale archives are re-packed. Their effect has no official-kit measurement.
 
**Walk-through: `data-hall-mep-routing`.** Rebuild a data hall from the drawing sheets and route cable tray, busway and chilled-water pipe as a clash-free IFC4 model written by a script.
 
<table><thead><tr><th>Step</th><th>Practising engineer</th><th>Agent, R1</th><th>With the harness (h_r5)</th></tr></thead><tbody><tr><td>Geometry basis</td><td>racks, containment, levels from the drawings</td><td>several rows unserved</td><td>all rows and consumers connected</td></tr><tr><td>Coordinate services</td><td>stacked zones, one service per level</td><td>26,102 clashing pairs</td><td>2 issues flagged at turn 152</td></tr><tr><td>Check before issue</td><td>clash detection run on the model</td><td>trusted its own summary</td><td>0 clashes at turn 208</td></tr></tbody></table>
 
**Where reasoning held.** Given measured findings (which pairs overlap, by how much), the model moved services, re-ran its script and reached zero clashes in 56 turns without breaking connectivity.
 
**Where it took shortcuts.** *Its own summary instead of a measurement*: in R1 the model reported success on 26,102 clashes. *The catalogue skipped*: on `roof-deck-design` every hard check failed because the chosen deck is not in the catalogue; the score was 0.14. *Edits after the last check*: the offset script failed on a function renamed after its last run. On one of my projects the reinforcement and prestressing drawings in use were not the current revision; catching it before the work went ahead saved a week. The edited-but-unrun script is the same fault.
 
**What separated passes from failures** (R1, pass = 0.5 or more):
 
<table><thead><tr><th>Grading</th><th>Tasks</th><th>Passed</th><th>Mean</th><th>Turns</th><th>$/task</th></tr></thead><tbody><tr><td>Rubric (LLM judge)</td><td>14</td><td>3</td><td>0.314</td><td>41</td><td>1.61</td></tr><tr><td>Checks (script)</td><td>12</td><td>0</td><td>0.159</td><td>184</td><td>5.29</td></tr><tr><td>Checks + judge</td><td>3</td><td>0</td><td>0.212</td><td>188</td><td>5.57</td></tr></tbody></table>
 
By discipline: civil 0.309 (9 tasks), mechanical 0.246 (7), electrical 0.188 (9), structural 0.187 (4). Script-graded design tasks cost 3.3 times more and scored half as much.
 
## 3. Cross-Model Generalizability
 
**Why the submission switches to Opus 5.5.** Most R1 points were lost in engineering content, which the harness cannot supply; a stronger model might. This is a reasoned bet, not a measured result: we had no compute credit left to test it. h12 passes `kit check --cancel-test`, with a local simulator of the Opus 5.5 API rules in place of the model. That shows the harness builds and speaks the API, not how it scores.
 
No second sponsored model has an official-kit run: our compute credit ran out, which also stopped a full h_r6 re-run after 15 of 29 tasks.
 
- Every graded number in this Writeup is GLM-5.2.
- GLM-5.2 scored 0 on the IFC tasks when the harness did not check the model itself; schema, constraint and clash checks lifted two of them. Whether that holds for other models is untested.
- Three `gemini-4` models were tried on 3 tasks each through the proxy. Every agent call returned HTTP 403 (billing eligibility), so there is no score.
 
## 4. Efficiency & Scaling
 
![Figure 2](https://raw.githubusercontent.com/bki-labs/ple-sitecheck/1630f69b9ca19c9c5dbc49de83107aaf906e98c5/writeup/fig2_score_cost.png)
 
*Figure 2: left, the 29 R1 tasks, score against agent cost. Right, the 10 re-run tasks, R1 (hollow) to last re-run (filled).*
 
- **Budget per task (R1):** mean 156 model calls, 115 turns, 11.7 M input and 0.29 M output tokens. Median 44 min, longest 136 of the 360 allowed.
- **Where the money goes:** 96.4% of input tokens hit the cache, yet the cached prefix was the largest cost line: $45.80 of $99.93 agent cost, against $36.94 for output and $17.19 for uncached input.
- **Cost per point:** $14.81. The 12 tasks under $2 averaged 0.339; the 17 above averaged 0.169.
- **Turns, not time, bound the run.** 13 tasks reached the 160-turn budget and averaged 0.168. More turns bought little; checks bought the two large gains.
 
## Limitations
 
- One attempt per task, judged locally by GLM-5.2, not the official judge; that judge returned no grade on 10 grading attempts across 4 trials.
- The submitted combination (h12 on Opus 5.5) is unmeasured. The two large gains are single attempts with earlier versions on GLM-5.2; no version after h7e has a full 29-task run.
- The harness adds no solver and cannot judge whether a magnitude is plausible; most lost points are in engineering content it does not check.
 
## 5. Reproducibility
 
Submitted commit = harness h12 with Opus 5.5. `artifacts/` was exported by the kit's `eval/run.py` from harness h7e on GLM-5.2; check out commit 1630f69 to reproduce that run. `tests/run_smoke.sh` needs no key. Numbers: `writeup/results_real.csv` via `stats_v6.py`; figures: `fig2_score_cost.py`, `fig3_failures.py`. No task-specific content.
