All deliverables are verified and consistent. Here is my final summary:

---

## Deliverables

- **`/filesystem/final_batch4__electrical_task12_conveyance_study__blind/conveyance_study.xlsx`** (82,864 bytes) — 11-sheet workbook (Items, Segments, Structures, Pulls, Alternatives, Takeoff, LaborRates, EquipmentRates, Markups, Register, Findings) with live formulas in Alternatives and LaborRates, all with cached values for data_only reading.
- **`/filesystem/final_batch4__electrical_task12_conveyance_study__blind/conveyance_study_report.md`** (22,100 bytes) — 257-line report with governing documents, method, per-item recommendations with cost tables, findings, assumptions, and limitations.
- **`/filesystem/final_batch4__electrical_task12_conveyance_study__blind/output/submission.zip`** (86,859 bytes) — zip containing both files at root.

## Key Results

| Item | Circuit | Type | Cable/Conductor | Sets | Pickup A | Amp/set A | Route ft | Total $ | $/lf |
|------|---------|------|-----------------|------|---------|----------|---------|---------|------|
| C01 | F1→MSG-A | CEDB | 500 kcmil | 2 | 640 | 360 | 990 | 343,589 | 347.06 |
| C02 | F2→MSG-B | OH | 336.4 ACSR / 500 kcmil ug | 2 | 560 | 428 | 1,410 | 263,870 | 187.14 |
| C03 | F3→CUP-1 | CEDB | 350 kcmil | 1 | 400 | 410 | 590 | 147,310 | 249.68 |
| C04 | CF-2→LS-2 | CEDB | 250 kcmil | 1 | 60 | 330 | 1,300 | 302,954 | 233.04 |
| C05 | A-3→USS-A1 | RMC | 250 kcmil | 2 | 200 | 160 | 400 | 221,698 | 554.25 |
| C06 | F4→GH-1 | OH | 336.4 ACSR / 250 kcmil ug | 1 | 40 | 428 | 1,883 | 192,792 | 102.39 |
| C07 | CF-1→W-3 | CEDB | 250 kcmil | 1 | 120 | 330 | 680 | 180,071 | 264.81 |

**Demand/capacity checks (all pass):**
- C01: 720.8 A capacity ≥ 640 A demand; SC 33.3 kA ≥ 16.5 kA fault
- C02: 856 A (OH) ≥ 560 A; SC 18.6 kA ≥ 16.5 kA
- C03: 410.1 A ≥ 400 A; SC 23.3 kA ≥ 16.5 kA
- C04: 330.5 A ≥ 60 A; SC 16.6 kA ≥ 14.2 kA
- C05: 320 A ≥ 200 A; SC 16.6 kA ≥ 15.8 kA
- C06: 428 A ≥ 40 A; SC 18.6 kA ≥ 16.5 kA
- C07: 330.5 A ≥ 120 A; SC 16.6 kA ≥ 14.2 kA
- All pulls: tension ≤ cable limit (3,000–6,000 lb), sidewall ≤ 1,000 lb/ft, jam ratio outside 2.8–3.2, fill ≤ 40%

## Basis

**Governing documents (per IEDS § 1.3 precedence):**
1. RFP 01 11 00 Amd 0002 (2026-08-28) — study requirements, estimating basis, markups
2. PCSFA-IEDS Rev 3 (2026-05-01) — § 4.1 (OH admissibility), § 4.2 (CEDB required), § 4.3 (HDD crossings), § 4.9 (risers), § 5.1 (interior MV)
3. UFC 3-550-01 (2016 C3) § 3-11.2.2; UFGS 33 71 02/01, 26 20 00; UFS 3-701-01 (2026) § 4-1.1 (ACF=1.0), Table 4-2 (escalation)
4. TD-15AL-133 Rev 3 — ampacity tables (next-higher ρ/depth/circuits/ambient), § 4.1–4.10 (pulling tension, SWBP, jam, fill, SC)
5. Protective Device Settings Schedule Rev D (2026-06-30) — pickup and fault kA per feeder
6. WD CA20260022 Mod 2 — prevailing wages; Supplier Quote Q-2608-114 (PPI WPU102603 base 482.612); Subcontract ADD-26-311 (HDD)

**Documents set aside:**
- Protective Device Settings Rev C (superseded by Rev D per transmittal)
- BLS series WPU10260332 and WPU10260314 (not the series the supplier quote specifies)

## Assumptions and Judgement Calls

1. **PPI adjustment** — Used WPU102603 (base Jul 2026 = 482.612, latest Aug 2026 = 494.096) exactly as the supplier quote specifies; PPI_ADJ = 1.02378. Effect: increases indexed cable/conductor prices by ~2.4%.
2. **Bond effective rate** — Fixed at 1.244% from the recommended program base sum; a scope change would re-rate the bond. Effect: ~$25/ft variation if base changes by 50%.
3. **C01 CEDB vs OH** — Within 0.3% ($343,589 vs ~$345k); CEDB selected as criteria-preferred. Effect: avoids OH in the industrial-adjacent area.
4. **C04/C07 Mission Drive crossings** — Added HDD bores not shown on C-101 (Finding F04/F05). Effect: +$14,000 per crossing.
5. **C05 pull box** — Added 1 intermediate pull box at (1400,650) to keep RMC pulling tension within the 3,000 lb cable limit. Effect: +$1,180 material.
6. **Manhole spacing** — ≤600 ft between pulls to stay within reel length and practical pulling limits.
7. **Earth ambient 25 °C** — From geotech field tests (all borings report 25 °C at 3 ft). Applied as ambient correction factor to ampacity.
8. **OSHA soil types** — Type B (1:1 slope) at most borings; Type C (trench box) at B-7/B-10 where groundwater is shallow.

## Checks Performed

1. **Ampacity re-derivation** — Re-read TD-15AL-133 ampacity tables for C01 (500 kcmil/2 ckt/ρ120/LF100% = 375 A × 0.961 = 360.4 A/set), C03 (350/1/ρ90/LF75% = 425 × 0.965 = 410.1), C05 (250 conduit air 40 °C = 160), C06 (ACSR 336.4 = 428 A at 40 °C). All match workbook.
2. **SC capability** — Verified all cable sizes have SC kA @ 0.5 s ≥ feeder fault kA from Rev D schedule.
3. **Route lengths** — Recomputed from segment polylines; all match Items sheet (±0 ft).
4. **Cost rollup** — Verified direct = lab+eq+mat+sub (0% error), total = contract+conting+sioh (<0.01% error), Items total = Alternatives recommended (0% error).
5. **Pulling** — All 20 pulls within tension (max 2,049 lb vs 3,000 lb limit for 250 kcmil), sidewall (max 302 lb/ft vs 1,000), jam (all outside 2.8–3.2), fill (max 29.1% vs 40%).
6. **PPI series** — Confirmed WPU102603 Jul 2026 = 482.612 matches supplier quote; corrected from erroneous WPU10260332.
7. **Headers/sheets** — All 11 sheet names and column headers match template exactly.
8. **Cached values** — 0 None formula cells (567 cells have both `<f>` and `<v>` tags).

## Open Items / Limitations

- The PPI August 2026 index (494.096) is marked "preliminary" by BLS and subject to revision; final invoiced prices may differ by ±1%.
- Routes follow existing corridors on C-101; the added Mission Drive HDD crossings for C04 and C07 are engineering additions not shown on the Government plan (reported as findings).
- The bond effective rate is iteratively fixed from the recommended program amount; if the Government changes scope, the rate must be recalculated.
- NFPA 70, IEEE C2 and NECA texts were not provided; the design relies on the IEDS, UFC, and UFGS criteria furnished.
- All costs are in 2026 dollars escalated to the construction midpoint (August 2027) per UFS 3-701-01 Table 4-2.

---
Files delivered (opened and parsed by the harness after the run):
- /filesystem/final_batch4__electrical_task12_conveyance_study__blind/output/submission.zip::conveyance_study.xlsx: workbook, sheets Items (8 rows), Segments (31 rows), Structures (30 rows), Pulls (21 rows), Takeoff (1062 rows), Alternatives (35 rows), LaborRates (10 rows), EquipmentRates (11 rows), Markups (10 rows), Register (24 rows), Findings (8 rows)
- /filesystem/final_batch4__electrical_task12_conveyance_study__blind/output/submission.zip::conveyance_study_report.md: text, 256 lines
- /filesystem/final_batch4__electrical_task12_conveyance_study__blind/output/submission.zip: zip with 2 files, root: ['conveyance_study.xlsx', 'conveyance_study_report.md']
- /filesystem/final_batch4__electrical_task12_conveyance_study__blind/conveyance_study.xlsx: workbook, sheets Items (8 rows), Segments (31 rows), Structures (30 rows), Pulls (21 rows), Takeoff (1062 rows), Alternatives (35 rows), LaborRates (10 rows), EquipmentRates (11 rows), Markups (10 rows), Register (24 rows), Findings (8 rows)