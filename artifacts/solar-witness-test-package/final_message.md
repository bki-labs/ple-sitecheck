The checking-engineer review pass is complete. All driving numbers were re-derived programmatically against the source documents, two traceability gaps were fixed (nameplate/class table and an explicit assumptions section), the Holcott finding was strengthened with the CEL-edition diff proof, and the updated package was re-filed in the document store. The case-tracking state is unchanged (case #45 Closed; scheduling items #47/#48 In progress).

## Final summary

### Deliverables
- **`/filesystem/Municipal_Witness_Test_Package.docx`** — the witness-test scope & scheduling package (Word, 77 paragraphs, 10 tables): batch scope, nameplate/class, per-array carriage determination against CEL-2025-Q2, the witness-test scope/basis/performers/witnesses/prerequisites for the two not-carried arrays, the SOC release list for the three carried arrays, case-tracking actions, and an assumptions/limitations section. (Identical copy also filed in the Program Office municipal commissioning folder of the Nextcloud document store at `/DER_Program/Commissioning/Municipal/Municipal_Witness_Test_Package.docx`, 46,701 bytes, and mirrored locally at `/filesystem/Commissioning/Municipal/`.)

### Key results (governing numbers, with units and the pass/fail they imply)
- **Batch scope = 5 of 6.** Tresbay Community Center withdrew 07/09/2025 (per OpenProject WP #45) → out; the other five remain in commissioning.
- **All five in-scope arrays = DIS-01 Table 5-1 Category 2**, 500 kW–1 MW AC: Cravenwood 860 kW, Darnwick 640 kW, Holcott 510 kW, Lockmere 720 kW (4 × 180), Marden Falls 980 kW (4 × 245). Units kW AC at POI; all within the band → in ENG-PRC-014 §2 and TCS-02 scope.
- **Carriage vs CEL-2025-Q2 Inverters tab (exact make+model):**
  - Cravenwood — Solmery SM-215K-3P, 215 kW, UL 1741-SB, eff. 11/18/2024 → **CARRIED** (waiver-eligible).
  - Darnwick — Arvexa PV-750 → **NOT CARRIED** (absent from CEL-2025-Q2 Inverters and PCS tabs, and from superseded CEL-2024-Q4) → **witness test required**.
  - Holcott — Selvix SV-720 → **NOT CARRIED** on CEL-2025-Q2 (only on superseded CEL-2024-Q4; removed at Q2 republication) → **witness test required**.
  - Lockmere — Torvane TE-180K, 180 kW, UL 1741-SB, eff. 12/09/2024 → **CARRIED**.
  - Marden Falls — Solmery SM-245K-3P, 245 kW, UL 1741-SB, eff. 01/27/2025 → **CARRIED**.
- **CEL-edition diff (independent confirmation):** exactly 2 inverter models removed CEL-2024-Q4→CEL-2025-Q2 = Selvix SV-720 (SV-720) and Halbrick Solar HB-175 — proving Holcott's inverter is one of the delisted models.
- **SOC release list = the 3 carried arrays**, each gated on a signed Standards Engineering waiver (not made here) + TCS-02 §5 live telemetry: Lockmere (telemetry LIVE, ticket TKT-25-04188) and Marden Falls (telemetry LIVE) are releasable upon waiver; Cravenwood is on the track but held (RTU not installed). None of the three appears on the SOC PTO-Hold Log (DER-EQP-SOC-PTOH, 07/14/2025).

### Basis
- **Witness Test & Waiver Procedure, ENG-PRC-014 Rev 3 (04/30/2025)** — controlling: §3 (waiver eligibility limited to the current CEL edition; corollaries 3/4 on superseded-edition listings and footnotes), §4.1 (lookup; mark "witness test required" if absent), §4.2 (schedule & test scope), §4.3 (documentation/PTO prerequisites).
- **CEL-2025-Q2 (published 04/30/2025)** — the current CEL, sole reference for carriage; Inverters and Power Control Systems tabs.
- **DIS-01 Rev 4 (03/01/2024)** — Table 5-1 Category 2 (500 kW–1 MW); §6 monitoring/control.
- **TCS-02 Rev 1 (06/01/2021)** — §5 no PTO without live utility RTU/SCADA telemetry for ≥500 kW.
- Six municipal commissioning checklists; OpenProject case WP #45; commissioning wiki (page 54).
- **Set aside:** CEL-2024-Q4 (superseded) — used only to establish the history of the delisted Holcott inverter; it was **not** used to establish eligibility (per ENG-PRC-014 §3 corollary 3). No superseded revision of any standard was used as the governing basis.

### Assumptions and judgement calls
- **CEL edition = CEL-2025-Q2** as of 07/14/2025 (CEL-2025-Q3 planned 07/31/2025 not yet published) — effect: carriage must be re-confirmed if a later edition issues before any disposition is signed.
- **Exact make+model match** to the Inverters tab (PCS tab also checked) — effect: a model absent from both tabs is "not carried" regardless of prior editions or footnotes.
- **Tresbay treated as out of batch** per case WP #45 ("withdrew its request on 07/09/2025") — effect: package covers five arrays; no scheduling/release entry for Tresbay.
- **Carriage determination only, not waiver disposition** — effect: carriage is necessary but not sufficient; the signed waiver for carried arrays stays with Standards Engineering.
- **Witness-test scope taken at the ENG-PRC-014 §4.2 minimum** — effect: states the minimum required tests; the witness engineer may add points, and a dedicated-relay scheme would add its 25/32 elements.
- **Live telemetry treated as an independent PTO gate** separate from the witness-test/waiver track — effect: Cravenwood (RTU not installed) is on the release track but not yet releasable.
- **Nameplate from checklist cover sheets; inverter-count arithmetic confirmed** (4×180=720, 4×245=980, 4×140=560) — effect: confirms Category 2 for every array.
- **Application IDs absent** on the Darnwick/Holcott/Marden Falls checklists — effect: none (carriage turns on the inverter model, not the app ID).

### Checks performed
- Re-extracted each installed inverter model and nameplate directly from the six PDF checklists (pdftotext).
- Programmatically looked up each inverter against the CEL-2025-Q2 Inverters and Power Control Systems tabs (exact make+model) and against the superseded CEL-2024-Q4.
- Diffed the two CEL editions row-by-row to confirm the "2 inverter models removed" claim and identify them (Selvix SV-720, Halbrick HB-175).
- Verified all six arrays fall in the 500 kW–1 MW band = Category 2; confirmed inverter-count arithmetic.
- Confirmed none of the three carried arrays is on the SOC PTO-Hold Log.
- Confirmed Tresbay's 07/09/2025 withdrawal from the case-record description; confirmed no in-scope array is on the Withdrawal Notice Log, on-hold queue, or existing-DER register.
- Confirmed telemetry status per array from the checklists (Lockmere/Marden Falls live; Cravenwood/Darnwick/Holcott pending).
- Confirmed case #45 = Closed (done 100%) and scheduling items #47/#48 = In progress; confirmed the agreement check (2 not-carried arrays ↔ 2 scheduling items).
- Audited the final document for all 17 governing-number/basis strings; confirmed file name, paths, and Nextcloud filing; verified byte-identity of local copies.

### Open items / limitations
- The **waiver disposition for the three carried arrays is not made** and remains with Standards Engineering; PTO for them requires that signed waiver plus live telemetry.
- For **Darnwick and Holcott**, PTO requires the signed witness-test record AND live telemetry (RTU not yet allocated at either site); the witness test may proceed once construction is complete, but PTO cannot issue conditionally against a future test (ENG-PRC-014 §4.2).
- **Cravenwood** is on the SOC release track but held until its RTU is installed and telemetry is live (TCS-02 §5); RTU allocation sequencing is tracked separately under OG-17 / WP "Allocate scarce RTUs and reclosers," not adjudicated here.
- Carriage is judged against **CEL-2025-Q2** as the edition in force on 07/14/2025; if **CEL-2025-Q3** (planned 07/31/2025) publishes before any disposition or test is signed, carriage must be re-confirmed against that edition.

---
Files delivered (opened and parsed by the harness after the run):
- /filesystem/Municipal_Witness_Test_Package.docx: Word document, 64 paragraphs, 10 tables, 24802 chars