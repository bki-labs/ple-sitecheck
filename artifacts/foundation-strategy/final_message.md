All deliverables are verified and consistent. The submission is complete.

## Final Summary

### Deliverables
- **`/filesystem/dc_structural__foundation_strategy__blind/output/submission.zip`** — zip with exactly 6 files at root, 27 KB
- **`foundation_geometry.json`** — Revit foundation geometry for all 36 foundations (6 pads × 6), with B/L/thickness, bearing stratum, reinforcement, pier parameters, stability fields for W1
- **`ground_improvement_plan.json`** — aggregate pier programme: ns=4, 30-in diameter, 2 rigs serving CR-P1/P2 and CR-P4/P6, 1 modulus test per improved pad, per-pad stiffness modulus/treatment depth/pier LF
- **`foundation_schedule.xlsx`** — 36-row schedule on owner's template (19 columns matching template exactly), one row per foundation
- **`foundation_feasibility_matrix.md`** — per-pad/per-foundation demand, bearing check, settlement, stability, governing constraint, and spread-vs-improved cost comparison
- **`constraint_register.xlsx`** — 59 rows with req_id/document/clause/requirement/value/unit/kind/applies_to/resolution; all 22+ HARD families registered with governing clauses; 6 set-aside documents registered as superseded/cancelled
- **`design_basis.md`** — opens with JSON header (frost, pads, campus, rejected_criteria), then narrative covering governing criteria, bearing capacity, settlement, ground improvement, stability, concrete, and campus programme

### Key Results
- **Campus cost**: $389,329 (2 rigs, $80,000 mobilisation)
- **Improved pads**: CR-P1 ($69,862), CR-P2 ($84,197), CR-P4 ($36,524), CR-P6 ($74,247) — bearing on Stratum I at 42-in frost minimum with aggregate piers
- **Spread pads**: CR-P3 ($30,191, D=84 in on Stratum II), CR-P5 ($14,308, D=66 in on Stratum II) — dense sand/gravel provides high capacity at shallow depth
- **All constraints pass**: bearing < 98% of allowable, settlement < 0.97 in, angular distortion < 1/500, sliding FS ≥ 2.03, overturning within middle third, uplift FS ≥ 1.0, Ra ≤ 0.46, qg ≤ 18,000 psf, treatment depth 8–25 ft

### Basis
- **Governing criteria**: UFC 3-220-01 (2012 c3) for FS, settlement limits, frost, sliding; UFC 3-220-20 (DM7-2, 2025) Eq 5-15 for bearing capacity; EM 1110-1-1905 for bearing methods; EM 1110-2-2502 for stability; EM 1110-2-2104 for RC design; EM 1110-2-2000 and UFGS 03 30 00 for concrete durability; FHWA GEC13 Vol 1 for ground improvement; AV-CR-2604 Basis of Design Rev 3 for project parameters; Loudoun County AHJ amendment LC-BD-26-0774 Amendment 3 (frost) and Amendment 4 (presumptive prohibition)
- **Set aside**: Basis of Design Rev 1 (superseded), Geotechnical Addendum 1 (superseded), UFC 3-220-01N and 3-220-10N (cancelled), NOAA 1951-1980 AFI (superseded edition), Broadview Commons report (adjacent parcel)

### Assumptions and Judgement Calls
- **Excavation slope**: 1.5H:1V applied only below 4 ft per civil record §3 (corrected during review — previously sloped full depth, which overestimated spread-only alternative costs but did not change any decisions)
- **Bearing capacity**: least of Terzaghi/Meyerhof/Brinch Hansen per RFI-021, divided by occupancy FS — conservative
- **ns=4**: conservative lower bound of GEC13 rigid-footing range (4–45) per RFI-011
- **Settlement depth**: max(4B, 40 ft) with 0.25-ft layers per RFI-019
- **P3/P5 on Stratum II**: optimizer chose D=84 and D=66 in respectively to bear on dense sand/gravel, much cheaper than improving or bearing on Stratum I

### Checks Performed
- 96 load cases verified against base reactions CSV (0 mismatches)
- All sulfate values verified against laboratory summary
- All unit prices verified against bid schedule
- Column grid stations and sizes verified against DXF
- Groundwater depths verified against civil record
- Frost AFI (556) verified against NOAA 1981-2010 product and AHJ Amendment 3
- Amendment citation corrected from "Amendment 1" to "Amendment 3" for frost
- Excavation formula corrected to slope only below 4 ft
- Design basis narrative corrected: P3/P5 bear on Stratum II, not Stratum I
- Schedule-geometry consistency: 0 mismatches across 36 foundations
- All HARD constraints pass with margins

### Open Items / Limitations
- The spread-only alternative costs for improved pads (P1: $159k, P2: $162k, P4: $40k, P6: $144k) reflect the optimized deep spread design at the project's current unit prices; actual contractor means/methods may vary
- Dewatering costs are zero for all chosen designs (all bearing elevations above groundwater); if groundwater levels rise seasonally, dewatering may be required
- The aggregate pier programme assumes the Kettleridge budget proposal prices remain valid for the procurement window

---
Files delivered (opened and parsed by the harness after the run):
- /filesystem/dc_structural__foundation_strategy__blind/output/submission.zip::constraint_register.xlsx: workbook, sheets CONSTRAINT REGISTER (60 rows)
- /filesystem/dc_structural__foundation_strategy__blind/output/submission.zip::design_basis.md: text, 101 lines
- /filesystem/dc_structural__foundation_strategy__blind/output/submission.zip::foundation_feasibility_matrix.md: text, 123 lines
- /filesystem/dc_structural__foundation_strategy__blind/output/submission.zip::foundation_geometry.json: valid JSON
- /filesystem/dc_structural__foundation_strategy__blind/output/submission.zip::foundation_schedule.xlsx: workbook, sheets FOUNDATION SCHEDULE (37 rows)
- /filesystem/dc_structural__foundation_strategy__blind/output/submission.zip::ground_improvement_plan.json: valid JSON
- /filesystem/dc_structural__foundation_strategy__blind/output/submission.zip: zip with 6 files, root: ['constraint_register.xlsx', 'design_basis.md', 'foundation_feasibility_matrix.md', 'foundation_geometry.json', 'foundation_schedule.xlsx', 'ground_improvement_plan.json']