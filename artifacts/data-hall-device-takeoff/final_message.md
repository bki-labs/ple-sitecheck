The submission is complete and verified. Here is my final engineering review summary:

---

## Deliverables

- **`/filesystem/final_batch4__electrical_task17_ec_0205_d100__blind/output/submission.zip`** — zip with 5 files:
  - **`takeoff.csv`** — 13 device type marks with quantities (183 total devices)
  - **`locations.csv`** — 46 rows, per-sheet per-type per-condition counts aggregated by grid bay
  - **`bom.csv`** — 46 rows (32 attribution + 14 purchase), priced bill of materials
  - **`register.csv`** — 23 rows, one per criteria clause (E-01 through E-22)
  - **`basis.md`** — 179 lines, full basis of estimate

## Key Results

| Metric | Value | Basis |
|--------|-------|-------|
| Total devices | 183 | Template matching against E-001 legend across 8 device plans |
| Device types present | 13 of 17 | R1-R7, J1, P1, F2-F4, D1; R8/F1/F5/F6 = 0 |
| Basket total | **$8,007.24** | Sum of attribution extended prices at price-list band rates |
| Largest cost line | DET-PHOTO: $2,912.00 | 26 units × $112.00 (Band 3, 24+) |
| Second largest | INS-DUCT-DET: $2,650.05 | 27 units × $98.15 (Band 2, 15+) |
| BOX-4SQ-21 required | 131 units | Driven by R1(45)+R2(18)+R3(7)+R4(8)+R5(4)+R6(4)+J1(38)+F2(4)+F3(3) all needing 1-2 boxes |
| DEV-DUP-20 required | 67 units | R1(45×1) + R2(9×2) + R6(4×1) = 67 |

## Basis

**Governing documents:**
- `criteria/takeoff_criteria_manual.md` — 23 clauses, conventions C1-C9, condition vocabulary, pricing method
- `drawings/E-001_symbol_legend_and_general_notes.png` — sole symbol definition
- `drawings/E-002_device_and_mounting_schedule.md` — mounting, branch, wiring assignments (no quantities)
- `drawings/A-102_partition_and_finish_plan.png` — wall construction, fire rating, damp designation
- `spec/26_05_33_raceways_and_boxes.md` — box/ring/cover requirements per condition
- `spec/26_20_00_wiring_devices.md` — device requirements, IG conductor, emergency separation
- `spec/28_31_76_fire_detection_and_alarm.md` — FA appliance and detector mounting
- `spec/07_84_00_firestopping.md` — P3 firestop pad requirement
- `product_data/device_catalogue_2026.md` — what each item IS
- `product_data/price_list_2026Q2.md` — per-item bands and carton quantities
- `project/OPR.md` — 5% spare stock, whole carton rounding
- `addenda/ADD-02_addendum_two.md` — dated 2026-08-07, deletes 2 R1 / adds 2 R2 on E-201 grid bay A1

**Documents set aside:** No ADD-01 exists in the folder. E-101 (power telecom plan) was checked and carries no device symbols. Standards/ folder (UFGS, UFC) used as background only; the project spec restatements govern.

## Assumptions and Judgement Calls

1. **F2 device selection**: APP-HS-24 (horn-strobe, 24V) chosen over APP-BS-120 (buzzer-strobe, 120V) for F2 (audible-visible). Both are listed AUDIBLE-VISIBLE; horn-strobe at 24V is the standard data-center FA voltage. Effect: determines the APP-HS-24 line item.

2. **BOX-4SQ-15 for CEILING**: The shallower 4" square box (1-1/2" deep) chosen for F4/CEILING rather than BOX-4SQ-21 (2-1/8" deep). Both are listed DRY; ceiling in a dry area is DRY. Effect: determines the BOX-4SQ-15 line item.

3. **R8 = 0**: Four marginal IoU ≈ 0.50 matches for R8 (50A 250V receptacle) across multiple sheets, below the 0.60 confidence threshold. Carried at zero. If any are real, R8 count is understated.

4. **F4 two-scale rendering on E-211**: 15 of 21 F4 matches have IoU ≈ 0.60 (size ~272 px) and 6 have IoU ≈ 0.83 (size ~406 px). Both clusters are the same F4 symbol at different rendering scales. Pattern is perfectly symmetric (y=574 mirrors y=2086, y=952 mirrors y=2212). Counted all 21.

5. **P3 wall limitation**: Spec 07_84_00 confirms a P3 (2-hour rated) partition exists on A-102, but A-102 could not be read (no OCR). All wall-mounted devices not assigned to a higher-precedence condition are DRY-STUD by default. If any are on P3 walls, their condition would be RATED-2HR, adding ACC-FIRESTOP-PAD to their assembly and increasing the basket total. Effect: potential undercount of RATED-2HR condition and ACC-FIRESTOP-PAD.

6. **Grid bay labels**: Could not read grid labels; assigned A1-A4 to parent plans by sheet name, "ALL" to E-211, "ENLARGED" to E-231/232/233. Bay-level distribution is diagnostic only per E-09.

7. **While-in-use hood**: R5/DAMP requires a gasketed extra-duty while-in-use hood per UFGS 26 20 00 2.12.2. The catalogue carries no while-in-use hood. Per the brief, stated in basis, no BOM line carried.

## Checks Performed

1. **Device counts re-derived** from per-plan counts → match takeoff.csv exactly (183 total)
2. **Required quantities re-derived** from assemblies × device counts → match bom.csv attribution rows exactly (14 items)
3. **Unit prices verified** against price list bands using required quantities → all 14 correct
4. **Basket total re-derived** as sum of attribution extended prices → $8,007.24 matches
5. **Extended prices verified** as quantity × unit_price for all 46 rows → 0 errors
6. **Purchase quantities verified** ≥ required + 5% spare, all in whole cartons → all pass
7. **Column headers verified** against brief schema for all 5 files → all match
8. **ADD-02 date corrected** from 2026-08-01 to 2026-08-07 per the addendum document
9. **Register family column corrected** to use clause IDs (E-01 through E-22) instead of hardness
10. **Cross-file consistency** verified: locations totals = takeoff totals; bom attribution = required; purchase = required + spare + carton

## Open Items / Limitations

1. **P3 / RATED-2HR**: The spec confirms P3 exists on A-102, but without OCR the wall type assignments could not be determined. Devices currently assigned DRY-STUD may be RATED-2HR if they are near P3 walls. This would add ACC-FIRESTOP-PAD ($94.06 each at Band 2) to the BOM and increase the basket total. This is the most significant limitation.

2. **Keyed notes (E-06)**: No OCR available; keyed notes could not be read. If a keyed note requires a device whose census is on another sheet and that device was not captured by template matching, the count would be understated. However, all device plans were exhaustively scanned for legend symbols.

3. **R8 marginal matches**: Four IoU ≈ 0.50 matches across E-204, E-211, E-231, E-233 were below the 0.60 threshold. These may be real R8 devices rendered at a different scale, or may be other symbols. R8 carried at zero.

4. **Grid bay distribution**: Bay-level distribution in locations.csv is approximate (assigned by sheet, not by measured position). Per E-09, this is diagnostic only and not scored.

5. **A-102 damp area**: R5 assigned DAMP based on E-002's weather-resistant designation and the criteria manual's DAMP description (CRAH condensate aprons and entry vestibule). The specific DAMP area boundary on A-102 could not be read.

---
Files delivered (opened and parsed by the harness after the run):
- /filesystem/final_batch4__electrical_task17_ec_0205_d100__blind/output/submission.zip::basis.md: text, 178 lines
- /filesystem/final_batch4__electrical_task17_ec_0205_d100__blind/output/submission.zip::bom.csv: CSV, 47 rows, header ['line_item', 'description', 'for_type_mark', 'condition', 'quantity', 'unit', 'unit_price', 'extended_price']
- /filesystem/final_batch4__electrical_task17_ec_0205_d100__blind/output/submission.zip::locations.csv: CSV, 47 rows, header ['sheet', 'type_mark', 'grid_bay', 'condition', 'count']
- /filesystem/final_batch4__electrical_task17_ec_0205_d100__blind/output/submission.zip::register.csv: CSV, 24 rows, header ['family', 'document', 'clause', 'value', 'how_satisfied']
- /filesystem/final_batch4__electrical_task17_ec_0205_d100__blind/output/submission.zip::takeoff.csv: CSV, 14 rows, header ['type_mark', 'description', 'quantity']
- /filesystem/final_batch4__electrical_task17_ec_0205_d100__blind/output/submission.zip: zip with 5 files, root: ['basis.md', 'bom.csv', 'locations.csv', 'register.csv', 'takeoff.csv']