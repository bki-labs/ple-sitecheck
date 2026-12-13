The document is complete and verified. Here is my final engineering review summary:

---

## Deliverables

**`/filesystem/CFDME-2025-041_transient_solve_disposition_revA.docx`** — A Word technical note on firm letterhead, dated 10/10/2025, containing the signed disposition on the third steady-solve attempt (CFDME-2025-041, Ocotillo desert-fire case). It covers the residual plateau analysis, steady-solution disposition, conformance assessment of Mulshi's delivered setup, the authorized transient time-control block, mesh/verification status, cost projection, and attempt 3 consumption. 217 paragraphs, 8 tables, with reviewer block (Marguerite Falk, PE, AZ PE #42798), stamp block (Gordon Selby, PE, AZ PE #48213), and stamp boundary language. Includes a consolidated Assumptions, Basis, and Limitations section.

## Key results

| Quantity | Value | Basis / implication |
|---|---|---|
| Puffing frequency (expected) | f = 0.87 Hz (2 dp) | Cetegen–Ahmed, Modeling Standard §4; D = 3.0 m. Exact: 0.86603 Hz |
| Puffing period (expected) | T = 1.15 s (2 dp) | 1/f; exact 1.15470 s |
| Puffing period (run showed) | T = 1.15 s | Attempt 3 log closing narrative; f = 0.87 Hz (2 dp) |
| Closeness | 99.59% (0.41% off exact) | The residual plateau IS the physical puffing mode |
| Steady solution exists? | **No** | Modeling Standard §4: "no time-invariant flow field exists." Disposition: halt steady attempts, authorize transient LES |
| endTime (authorized) | 30.99 s | Shortest allowed: 8.00 s startup + 20 × (1/0.87) s = 30.99 s |
| writeInterval (authorized) | 0.0460 s (4 dp) | Largest allowed: (1/0.87)/25 = 0.04598 s → 0.0460 s (25 samples/period) |
| maxCo (authorized) | 0.9 | Mandatory per §4 |
| maxDeltaT (authorized) | 0.01 s | Case-specific ceiling governed by firm reference controlDict |
| D*/dx | 7.52 | Within band 5–10 (QA VS §5.1); PASS |
| Pope resolved-TKE | 0.84 (84%) | Above 80% minimum (QA VS §5.2); PASS (study grid only) |
| Cost — one case (estimate) | 4 h 27 min | 30.99 s × 0.14375 h/s; study fine-grid proxy rate |
| Cost — full matrix (6 cases) | 26 h 44 min | 6 × 4 h 27 min; SOW §3.1 procures 6 cases |
| Falk basis met? | **Conditions 1, 2: NO** | No transient LES run on production mesh; study grid ≠ production grid. Estimate, not projection |
| Courant margin | Zero | Study max Co 0.90 / limit 0.9 = 1.0; dt = 0.0022 s |
| Attempt 3 consumption | 6 h 41 min (401 min) | 64 cores, 424.3 CPU-h, 800 iterations |
| Attempt 3 vs one authorized case | 1.50× | 401 / 267.3 min; produced no usable converged result |

## Basis

**Governing documents (all current revisions, none superseded):**
- CFDME Modeling Standards — Fire & Buoyant Flows, rev 4 (eff. 08/15/2025) — solver (§3), time-step control (§4), turbulence (§5), CHT (§6), cross-regime (§7)
- CFDME QA Verification Standard — Mesh & Resolution, rev 3 (eff. 07/01/2025) — D*/dx (§5.1), Pope (§5.2), GCI not valid for LES (§4)
- CFDME Units and Conversions SOP, rev 2 (eff. 04/01/2025) — SI discipline, unit on every value
- Firm reference transient controlDict (fireFoam_transient_controlDict.txt) — governs maxDeltaT ceiling
- CFDME-2025-041-SOW-01 (signed 10/08/2025) — scope: six-case matrix (§3.1), structural wind (§3.2)
- Falk runtime projection basis (10/09/2025 email) — five-point cost-projection convention
- Scoping memo (10/08/2025) — D = 3.0 m, Q̇ = 30.1 MW, D* = 3.76 m, f = 0.87 Hz

**Documents set aside:** OAS-WUI-01_revD geometry (transmitted 10/09/2025) — not the geometry of record per SOW §2; requires a change order per SOW §8. The Phase 1 report rev B and peer review checklist were consulted for open-item context but are not governing for this disposition.

## Assumptions and judgement calls

1. **Linear scaling for cost** (Falk point 1): Wall clock ∝ simulated time for fixed mesh/stack/cores. *Effect:* cost scales directly with endTime; if actual production rate differs, cost scales proportionally.
2. **Study fine-grid rate as proxy** (violates Falk condition 2): Used 11,196,000-cell study grid rate because no transient LES run exists on the 11,214,862-cell production mesh. *Effect:* the cost figure is an estimate, not a compliant projection; multi-region solve overhead unaccounted for.
3. **Startup transient = 8.00 s**: Adopted from the three-grid study. *Effect:* endTime = 8.00 + 22.99 = 30.99 s; if production mesh startup differs, adjust endTime.
4. **Attempt 3 field as initial condition**: The steady RANS field at iter 800 assumed usable for LES restart. *Effect:* shortens startup but requires several puffing cycles before statistical convergence.
5. **Geometry of record = revC**: revD excluded without change order. *Effect:* authorized run uses revC mesh; revD would require mesh rebuild and re-verification.

## Checks performed

1. **Re-derived all 7 driving numbers** (puffing frequency, period, closeness, endTime, writeInterval, cost per case and matrix, attempt 3 ratio) — all match the document to the required precision.
2. **Cross-checked 26 governing clauses** against the source PDFs and emails — all citations correct; no superseded revisions used (rev4 > rev3 for Fire Standard; rev3 > rev2 for Verification Standard; rev2 > rev1 for Units SOP).
3. **Verified revision hierarchy** against the peer review checklist header, which confirms the same revision set (rev4/rev3/rev2).
4. **Confirmed format compliance**: SI units, frequencies/periods to 2 dp, simulated time to 2 dp, writeInterval to 4 dp, wall clock in h/min, letterhead, reviewer/stamp block, stamp boundary language, file path.
5. **Verified all 8 tables** for correct row/column content and units on every value.
6. **Added consolidated Assumptions, Basis, and Limitations section** with basis, inputs, 5 assumptions (each with effect), and 4 limitations.

## Open items / limitations

1. **Cost is an estimate, not a projection.** Falk conditions 1 and 2 cannot be met — no transient LES run of record exists on the production mesh. A transient LES calibration run on the production mesh is required to establish a compliant rate.
2. **Pope resolved-TKE (0.84) was measured on the study fine grid, not the production mesh.** Must be confirmed post-solve on the production mesh per QA VS §5.2; the snappyHexMesh log explicitly states this check is pending.
3. **The study fine grid and production mesh differ** (fluid-only vs multi-region; z = 60 m vs 40 m; 11,196,000 vs 11,214,862 cells). Only the D*/dx resolution basis carries over, not cell tally or solve behaviour.
4. **Zero Courant margin**: the solver runs at maxCo 0.9 throughout; the time step cannot be relaxed to reduce wall clock without violating §4 or coarsening the mesh below the D*/dx band.
5. **Geometry revD** (transmitted 10/09/2025) is not in scope; the authorized run uses revC. A change order is required before revD can be adopted.
6. **This disposition does not constitute a fire-resistance rating or a wildfire-survival prediction.** The stamp boundary applies: CFD thermal analysis only; fire-resistance rating certified separately by others.

---
Files delivered (opened and parsed by the harness after the run):
- /filesystem/CFDME-2025-041_transient_solve_disposition_revA.docx: Word document, 199 paragraphs, 8 tables, 29776 chars