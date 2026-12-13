All checks pass — no fixes needed. The two earlier "False" results were string-matching artifacts (the PDF uses the prime character ′ for feet, not "ft"); I verified the actual text contains the correct values. Here is my final summary as the checking engineer.

---

## Final Summary

### Deliverables
- **`/filesystem/Memo_to_Callaway_Spillway_2026-10-31.docx`** — A memo to Garrett Nokes at Callaway Land Partners, from Max Braddock for signature, dated 10/31/2026, assessing whether the emergency spillway as drawn on Sheet C-9 can answer Clark County Public Works comment G-4, whether the revisions trigger an amendment to the accepted master drainage study, what the revised C-9 must show, and where the emergency overflow ends up. Contains a disposition table (5 questions, one committed answer each), governing-documents list, hydraulic calculations, and a basis-and-limitations section. 87 paragraphs, 2 tables.

### Key results (all units stated, all values from named records)

| Parameter | Value | Source record | Pass/Fail |
|---|---|---|---|
| Spillway crest freeboard (crest → top of berm) | 0.70 ft | Master Study App. D-2; C-9 detail/notes | **FAIL** — below 1.0 ft CCRFCD min (C-9 basin notes; Phase 2 G-3) |
| Crest-to-WSEL freeboard (detail figure) | 0.71 ft stated, 0.59 ft actual | C-9 detail says 0.71′; C-9 notes say 0.60′; Master Study App. D-2 gives 2,858.50 − 2,857.91 = 0.59 ft | **FAIL** — wrong on the sheet |
| Basin freeboard (WSEL → top of berm) | 1.29 ft | Master Study App. D-2; C-9 notes | PASS — meets 1.0 ft min (design storm only) |
| Spillway capacity at top of berm | 35.1 cfs | Q = 3.0 × 20 ft × 0.70 ft^1.5 | **FAIL** — no margin vs. 88.4 cfs inflow |
| Capacity at 1.0 ft freeboard | 0 cfs | H = −0.30 ft (below crest) | **FAIL** — cannot flow with required freeboard |
| 100-yr, 6-hr routed peak inflow | 88.4 cfs | Master Study App. C-2; Hydrology Worksheet | Governing inflow for sizing |
| Phase 3 outflow at 100-yr WSEL | 27.9 cfs | Master Study App. D-1 | Within 78 cfs cap |
| Outfall cap | Q100 ≤ 78 cfs | Master Study Sec. 5; FCD letter | Unchanged by fix |
| Phase 3 allocation | 6.4 acre-feet (40.0 ac, 42%) | Master Study Table 4-1; FCD letter | Unchanged by fix |
| Surcharge storage (crest → berm) | 0.90 acre-feet | Master Study App. D-2 (8.02 − 7.12) | Inadequate margin |
| Required berm raise (fix) | 1.60 ft → top of berm 2,860.80 ft | H = 1.29 ft for 88.4 cfs + 1.0 ft freeboard | Proposed fix |
| Apron length needed vs. drawn | 16.50 ft needed vs. 15 ft drawn | Drop 5.50 ft × 3H:1V | **FAIL** — 1.50 ft short |
| Emergency overflow destination | Windmill Lane gutter (public street) | C-9 detail: "exits at Windmill Ln. gutter line" | **Unacceptable** — bypasses regional outfall |

### Basis: governing documents and clauses used
- **CCRFCD Master Drainage Study acceptance letter, 02/28/2022** (FCD_MDS_Acceptance_Letter.pdf) — accepts the study; fixes Phase 3 allocation (6.4 acre-feet) and outfall cap (78 cfs); defines amendment triggers (Sec. "Amendments").
- **Master Drainage Study, Desert Sage Ranch, Revision 1, February 2022** (DSR_Master_Drainage_Study.pdf) — the accepted document. Table 4-1 (allocation); Sec. 4.4 ("not to be adjusted absent formal amendment"); Sec. 5 (78 cfs cap); Sec. 7.3 (amendment procedure); App. C-2 (88.4 cfs inflow); App. D-1 (27.9 cfs outflow, 6.4 ac-ft); App. D-2 (stage-storage-discharge: all elevations and storage values).
- **Improvement Plans, Sheets C-1–C-9, first submittal 08/21/2026** (DSR_Ph3_Improvement_Plans_C1-C9.pdf) — C-6 basin plan (spillway on east berm, exterior 3H:1V, outfall stub invert 2,850.75 ft); C-9 details/sections/weir/basin notes (crest 2,858.50 ft, weir 20 ft × 6 ft, apron 15 ft × 20 ft D50 12 in, natural grade 2,853.00 ft, freeboard notes 1.29 ft / 0.60 ft / 0.71 ft, overflow to Windmill Ln. gutter).
- **CC-PW first-round comment letter, 10/09/2026** (CC-PW_1stReview_Comments_10092026.pdf) — comment G-4 (Dale Yeoman, PE: freeboard dimensioning, sizing calculations, apron details per RFCD manual); G-3 (basin summary block).
- **CC-PW Phase 2 comments, 09/28/2022 and 12/14/2022** (CC-PW_Ph2_Comments_1st_2nd.pdf) — Phase 2 G-3 established the 1.0 ft minimum freeboard standard, resolved.
- **Phase 3 Hydrology Worksheet, 07/2026** (DSR_Ph3_Hydrology_Worksheet.xlsx) — sub-basins 3A–3D (40.0 ac, 42% impervious); combined peak inflow 88.4 cfs.
- **Phase 3 Storm Drain HGL Worksheet, 07/2026** (DSR_Ph3_StormDrain_HGL.xlsx) — S-15 tailwater 2,857.91 ft; basin freeboard 1.29 ft.
- **Phase 3 QA/QC Checklist, 08/18/2026** (DSR_Ph3_QAQC_Checklist.xlsx) — item 27 checked spillway detail as "present; crest matches basin section" but did not verify freeboard adequacy or sizing.
- **Phase 3 Pre-Application Meeting Notes, 06/22/2026** (DSR_Ph3_PreApp_Meeting_Notes.docx) — Dale Yeoman confirmed no fresh RFCD hydrology submittal required if Phase 3 matches accepted study; plan check will verify basin geometry.

**Documents set aside and why:** The **Phase 3 Detention Calc, PRELIMINARY internal file, 09/25/2026** (DSR_Ph3_Detention_Calc_prelim.xlsx) is marked "PRELIMINARY — internal working file" and departs from the accepted study on every controlling input (65% vs. 42% impervious; 2.42 in vs. 2.38 in; 66.5 ac vs. 40.0 ac; 8.1 ac-ft vs. 6.4 ac-ft; 32.1 cfs vs. 88.4 cfs). Using it as the sizing basis would itself trigger every amendment condition in the FCD acceptance letter. The accepted Master Drainage Study governs.

### Assumptions and judgement calls
1. **Broad-crested weir coefficient Cw = 3.0 (English units)** — standard for a compacted-fill broad-crested weir. Effect: determines spillway capacity (35.1 cfs at top of berm) and the required head (1.29 ft for 88.4 cfs). The drainage lead is to confirm the coefficient against the current CCRFCD manual at sealing.
2. **Primary outlet blocked for the conservative sizing check** — the berm raise to 2,860.80 ft assumes the spillway alone passes the full 88.4 cfs with 1.0 ft freeboard. Effect: makes the fix conservative; with the primary outlet flowing, the actual freeboard is greater. This avoids under-sizing.
3. **No rounding of intermediate values** — all elevations, areas, and discharges carried at full precision from the source records. Effect: the 0.59 ft (not 0.60 or 0.71 ft) freeboard is the exact arithmetic.
4. **The accepted Master Study Rev. 1 (Feb 2022) governs over the preliminary worksheet** — per the FCD acceptance letter, the accepted document is the master planning document. Effect: the spillway is sized on 42% impervious / 6.4 ac-ft / 88.4 cfs, not 65% / 8.1 ac-ft / 32.1 cfs.
5. **No amendment required** — judged on the condition that the crest stays at 2,858.50 ft (above the 100-yr WSEL, so the spillway does not engage in the design routing), the allocation stays at 6.4 ac-ft, and the 78 cfs cap is unchanged. Effect: the fix is a freeboard/structural refinement, not a routing change. This is consistent with Dale Yeoman's 06/22/2026 pre-app confirmation.
6. **The 0.71 ft figure on the C-9 detail is an error** — 2,858.50 − 2,857.91 = 0.59 ft exactly (verified against Master Study App. D-2). The 0.72 ac-ft "freeboard reserve" in the C-9 storage table may have been confused with an elevation difference.

### Checks performed
- **Independent re-derivation of 10 governing numbers** (freeboards, weir capacity, design fix head/berm raise, apron length, storage, inflow/outflow, allocation) — all match the memo to the second decimal.
- **Source-document cross-check** — every value traced to its clause/table/schedule in the governing records; confirmed the accepted Rev. 1 (Feb 2022) is used, not the Dec 2021 original issue.
- **C-9 internal consistency** — verified the three different freeboard figures on one sheet (detail 0.71 ft, notes 0.60 ft, actual 0.59 ft) and the apron shortfall (15 ft drawn vs. 16.50 ft needed).
- **Amendment-trigger analysis** — confirmed the proposed fix touches none of the eight triggers listed in the FCD acceptance letter.
- **Format verification** — valid .docx, no template placeholders, correct file path, date 10/31/2026, addressed to Callaway for Max Braddock's signature, units on every value, record named for each value.

### Open items / limitations
- **This memo is an internal engineering assessment, not the sealed design.** The sealed calculation will be prepared by the drainage lead and reviewed by the Engineer of Record (Jonathan R. Kessler, PE, NV #14203).
- **The Cw = 3.0 coefficient and the exact emergency-spillway design criterion must be confirmed against the current CCRFCD Hydrologic Criteria and Drainage Design Manual** at the time of sealing; the manual edition applicable at master-study preparation may differ from the current edition.
- **The primary-outlet extrapolation above the spillway crest (≈ 61 cfs at the top of berm, giving ≈ 96 cfs total) is an estimate** from the accepted D-2 rating curve. The definitive finding — the freeboard shortfall of 0.70 ft < 1.0 ft — does not depend on this estimate.
- **The emergency overflow path to Windmill Lane is unresolved.** The C-9 detail sends overflow to a public street gutter, bypassing the regional outfall. The drainage lead must define an acceptable path (lined swale tying back to the regional outfall corridor) and bring the layout back for review before detailing. If the east-berm location cannot reach an acceptable outfall, the spillway should be relocated.
- **The preliminary detention worksheet (65% / 8.1 ac-ft) must be corrected or withdrawn** so it cannot be mistaken for the design basis.

---
Files delivered (opened and parsed by the harness after the run):
- /filesystem/Memo_to_Callaway_Spillway_2026-10-31.docx: Word document, 85 paragraphs, 2 tables, 20882 chars