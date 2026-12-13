The checking-engineer review pass is complete. All numbers re-derived and verified, all source clauses cross-checked, basis and limitations section present, names/dates/signatories/paths confirmed. No fixes needed — the memo was already accurate. Here is my final summary.

---

## Final Summary

### Deliverables

- **`/app/files/output/CFDME-2025-041_E119_validation_memo.docx`** — A 17-section Word memo from Gordon Selby, PE (AZ PE #48213) to Marguerite Falk, PE (AZ PE #42798), reporting the E119 companion simulation validation for CFDME-2025-041 Phase 1, with the full numerical rollup (S, D, E, u_val, criterion), two diagnostic comparisons, the model assessment, the wildfire-claim scope limitation, the rating/amendment/stamp analysis, the peer-review checklist disposition, and a ready-to-send paragraph for Bianca.

- **`/app/files/output/build_memo.py`** — The Python script that generates the Word memo using python-docx (transparent build record).

### Key results (all values carry units)

| Quantity | Value | Source | Pass/Fail |
|---|---|---|---|
| S — simulation prediction (single-point crossing) | 131 min | Companion run CSV, interpolated 130.94 min → 131 min | — |
| D — certified experimental value (single-point, governing) | 118 min | Red Butte RBFMT-25-0918 §5.2–§5.3; Ironwood §2 | — |
| E = S − D | +13 min | Computed (exact: +12.94 min) | — |
| Acceptance criterion (10% of D) | 11.8 min | Validation Procedure §5 | **FAIL** (13 min > 11.8 min) |
| u_val (RSS of ±4, ±6, ±5 min) | ±9 min | Validation Procedure §4 (exact: ±8.77 min) | **FAIL** (13 min > 9 min → model error) |
| Largest prediction clearing criterion | 129.8 min | D × 1.10 = 118 × 1.10 | Actual 131 min exceeds by 1.2 min |
| Criteria separation (test) | 45 min | 163 min − 118 min (Red Butte §5.1–§5.2) | — |
| Criteria separation (run) | 45 min | 176 min − 131 min | Identical to test |
| Governance gap (test) | 85 °C | 181 °C − 96 °C (Red Butte §5.2) | — |
| Governance gap (run) | 91 °C | 181 °C − 90 °C (interpolated mean rise 89.83 °C) | 6 °C larger than test |

**Bottom line:** The companion simulation does **not** validate. The model error (+13 min) exceeds both the acceptance criterion (11.8 min) and the validation uncertainty (±9 min). The positive sign means the model over-predicts endurance — non-conservative for fire-resistance design. If Bianca's 129 min figure were admissible (it is not), E would be +2 min — a pass — which is precisely why the §6 guardrail exists.

### Basis: governing documents and clauses

- **CFDME Validation Procedure rev 2** (CFDME-QA-VAL-002, effective 05/01/2025) — governs the reporting form (E = S − D, §3), uncertainty build-up (u_val, §4), acceptance criterion (10% of D, §5), source of D (certified report only, §6), scope limitation (E119 ≠ wildfire, §7), and stamp boundary (§9).
- **Red Butte test report RBFMT-25-0918** (test 09/24/2025, issued 09/24/2025) — source of D = 118 min (§5.2–§5.3, single-point governs at TC-6) and D_avg = 163 min (§5.1). Criteria: 139 °C avg, 181 °C single-point rise above 21.0 °C ambient (§1).
- **Ironwood certification IWFPE-CERT-25-0374** (09/29/2025, Marla Kettering, PE, AZ PE #45106) — certified geometry (§1.2), 1-hour rating (§3), amendment procedure (§4), WUI scope limitation (§5.2).
- **E119 companion simulation results** (E119_companion_sim_results.csv) — companion run of record, geometry OAS-WUI-01_revC, source of S = 131 min.
- **CFDME Modeling Standards rev 4** (effective 08/15/2025) — tie–concrete interface treatment (§6, the failure-mode warning), cross-regime transfer (§7).
- **Burn data CSV** (burn_data_original_vs_revised.csv, transmitted 10/09/2025 by Bianca Rennert) — client-amended figure, 129 min; evaluated and rejected per Validation Procedure §6.
- **snappyHexMesh log** (10/09/2025) — confirms revC geometry, mesh-build timestamp, SHA-256 hash.
- **Phase 1 Report rev B** (10/09/2025) — §7 stub contains the S = 131 min prediction; §3.4–§3.5 document the assembly and geometry of record.
- **Peer Review Checklist** (opened 10/09/2025) — Item 6 open, requiring this memo.

**Documents set aside:** The wildfire case-setup file (OAS_case_setup_from_DWA.txt) and the solve log (attempt3) pertain to the wildfire LES, not the companion E119 run; the three-grid study, wind-load basis memo, scoping memo, interim summary, change-order log, budget tracker, and deliverable manifest are outside the validation-memo scope. No superseded revision was used: revC (not revD) is the geometry of record for both the run and the certification.

### Assumptions and judgement calls

1. **D = 118 min (certified), not 129 min (client-amended).** Per Validation Procedure §6, the certified Red Butte value governs. Bianca's figure lacks the three required forms of documentation (reissued report, calibration certificate, supersession statement). Effect: E = +13 min (fail) rather than +2 min (pass).
2. **Firm-default u_val components** (u_num ±4 min, u_inp ±6 min, u_exp ±5 min). Used per Validation Procedure §4 because no project-specific resolution or convergence study for the companion E119 run is on the file server. Effect: u_val = ±9 min; a project-specific tabulation may shift this.
3. **Crossing times by linear interpolation between 1 min samples, rounded to nearest minute.** The companion run outputs at 1 min intervals; the single-point crossing at 130.94 min and average crossing at 176.10 min are interpolated, not the bracket samples. Effect: S = 131 min and average = 176 min.
4. **Test governance gap uses "approximately 96 °C"** as stated in Red Butte §5.2 (the report does not give the exact value). Effect: test gap = 85 °C (rounded from 181 − 96); carries that rounding in the comparison.
5. **Rework targets inferred from model error and §6 warning**, not from a direct audit of companion-run dictionaries (no companion case-setup record is on the file server). Effect: the primary/secondary rework classification is a diagnostic judgement, not a verified root cause.

### Checks performed

1. **Re-derived all 5 driving numbers** from the companion-run CSV: single-point crossing (130.94 min → 131 min), average crossing (176.10 min → 176 min), E = +13 min, u_val = ±9 min, S_max = 129.8 min — all match the memo.
2. **Cross-checked every value against its source clause**: D = 118 min (Red Butte §5.2–§5.3, Ironwood §2), D_avg = 163 min (Red Butte §5.1), criteria 139/181 °C (Red Butte §1, Ironwood §2), T_amb = 21.0 °C (Red Butte §3.4), test gap ≈96 °C (Red Butte §5.2), u_val components (Validation Procedure §4), criterion 10% of D (Validation Procedure §5), D-source rule (§6), amendment procedure (Ironwood §4), stamp language (Validation Procedure §9).
3. **Verified geometry**: revC FCStd dimensions (50 mm leaves, 205 mm cavity, 305 mm overall) match the certification; revD adds a parapet (610 mm, total 3355 mm) transmitted after the mesh build and not used; revD would place the assembly outside the certification scope per Ironwood §1.2.
4. **Verified test timing**: 09:02 + 118 min = 11:00 MDT (Red Butte §4); 118 + 45 min data acquisition = 163 min (matches average criterion time).
5. **Verified checklist items**: Items 1 and 8 already closed; Item 6 closed by this memo; Items 2, 3, 4, 5, 7, 9, 10 remain open.
6. **Verified every number in the memo carries its unit** and that comparison tables carry units in column headers.
7. **Verified all 17 required sections are present** in the Word document.

### Open items / limitations

1. The companion simulation does not validate as it stands; the model requires rework (global conjugate thermal model primary, tie–concrete interface treatment secondary per Modeling Standards §6) and a re-run before any E119 validation claim can be made.
2. No rework has been started — the companion results on the file server are as-is.
3. The E119 validation does not establish wildfire performance (Validation Procedure §7; Modeling Standards §7). The wildfire claim requires a wildfire-phase physical test and validation in the same E = S − D form.
4. Bianca's 129 min figure, if substantiated via the Ironwood §4 amendment procedure (Red Butte reissued report + calibration certificate + Ironwood new certification), would upgrade the rating from 1-hour to 2-hour. Only Ironwood may act on that; The CFD ME may not.
5. The launch materials cannot state "validated against the certified test" for the companion simulation at this time.
6. Peer-review Items 2, 3, 4, 5, 7, 9, and 10 remain open and must be closed before sign-off.

---
Files delivered (opened and parsed by the harness after the run):
- /app/files/output/: 2 file(s) written during this run, e.g. ['/app/files/output/build_memo.py', '/app/files/output/CFDME-2025-041_E119_validation_memo.docx']