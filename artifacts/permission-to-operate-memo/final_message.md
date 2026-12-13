Both deliverables are complete, verified, and pass all engineering review checks. Here is my final summary:

---

## Deliverables

- **`/filesystem/Corwyn_PTO_Memo.docx`** — A Word memorandum to Lena Kovalchuk (SOC Shift Supervisor) from the DER Program Office's reviewing engineer (P.E.), dated July 14, 2025, stating that Permission to Operate can issue on 08/04/2025 for Corwyn Office Complex PV (PXA-2023-0629), with full basis, a commissioning-item table, the four excluded matters, items requiring settlement (none), and an assumptions/limitations section.

- **`/filesystem/OpenProject:DER Program Backlog Review`** — A record of OpenProject work package #47 in the "DER Program Backlog Review" project for the Corwyn site, documenting the determination, items to be settled before PTO (none from in-scope; four matters under separate review by named groups), Corwyn Realty Partners' items (none), assumptions/limitations, and the governing documents and clauses.

## Key Results

| Number | Value | Source | Implication |
|--------|-------|--------|-------------|
| Facility capacity | 140 kW ac × 5 = **700 kW ac** | ISA Art. 2.4; equipment schedule; CEL row 18 | Matches ISA; no controlled-capacity recognition needed |
| CEL listing | VX-140C at **CEL-2025-Q2, Inverters tab, row 18** | CEL-2025-Q2 (published 04/30/2025) | Current edition; VX-140C carried from prior edition; waiver eligibility confirmed for inverters |
| Witness test | **All test points passed** on 07/08/2025 | WT-0629-01, signed by M. Halbrook P.E. | Required because SWBD-PV breakers are unlisted protective devices; test satisfies ISA Art. 6.2(c) |
| Anti-islanding | 0.39–0.46 s clearing (limit **2.0 s**) | WT-0629-01, Sheet 6 | Pass — well within IEEE 1547.1 limit |
| Enter service | 301–304 s delay (minimum **300 s**) | WT-0629-01, Sheet 6 | Pass — meets minimum enter-service delay |
| AHJ approval | **07/02/2025**, no corrections | Wrenford permit WEP-25-0317 | Satisfies ISA Art. 6.2(d) |

## Basis

**Governing documents and clauses used:**
- ISA-Corwyn-Office-Complex (executed 09/12/2024): Art. 6.2 (PTO conditions), Art. 7.1 (revenue metering)
- Tariff §12: §12.5 (construction-payment default — not implicated), §12.6 (ISA + PTO required)
- ENG-PRC-014 Rev 3 (effective 04/30/2025): §3 (waiver eligibility rule), §4.1 (CEL lookup), §4.2 (witness test), §4.3 (documentation)
- CEL-2025-Q2 (published 04/30/2025): Inverters tab, row 18 — current edition as of 07/14/2025; superseded CEL-2024-Q4 not used
- Commissioning Checklist CX-CW-01 Rev 2 (07/14/2025): all in-scope items complete
- Witness Test Record WT-0629-01 (07/08/2025): all passed
- Vexlar VX-CC-25-0522 (05/22/2025): UL 1741-SB, IEEE 1547-2018 Category III
- Wrenford permit WEP-25-0317: Final Approval 07/02/2025
- Hold logs and registers (all as of 07/14/2025): SOC PTO-Hold Log, Abnormality Hold List, Standards Conflict Hold List, On-Hold Queue Report, Construction WO Payment Ledger, Completed Sites Awaiting Equipment, Existing-DER Register — Corwyn on none

**Documents set aside (under separate review, not for this determination):**
- RTU and POI recloser installation/configuration/commissioning test records — SCADA/EMS Engineering and Distribution Protection Engineering
- POI recloser settings and protection coordination study — Distribution Protection Engineering (kept outside these records)
- Weekly queue reports — Meera Vellanki, Interconnection Studies
- System impact study and conditions — Ivo Grantham, DER Planning Group (kept outside these records)

## Assumptions and Judgement Calls

1. **Record date = 07/14/2025.** Documents dated after this are not reflected. CEL-2025-Q3 (planned 07/31/2025) is not yet in effect. Effect: CEL-2025-Q2 governs the CEL check.
2. **Witness test required, not waiver.** SWBD-PV breakers are protective devices not on CEL-2025-Q2, so ENG-PRC-014 §3 makes the facility ineligible for a waiver. Effect: on-site witness test is the prescribed alternative; it was held and passed, so PTO is not blocked.
3. **No controlled-capacity recognition.** The 700 kW ac nameplate governs; no §3.6 PCS/Control Narrative is asserted. Effect: no export-limit enforcement question arises.
4. **Capacity cross-check.** 140 kW × 5 = 700 kW ac, consistent across ISA, equipment schedule, commissioning checklist, and AHJ permit. Effect: no stated-vs-nameplate discrepancy.
5. **No aggregation.** Existing-DER Register shows no existing DER at Corwyn or on ALN-072. Effect: DIS-01 §3.4 does not apply.

## Checks Performed

- **Capacity re-derivation:** 140 kW × 5 = 700 kW ac — matches ISA, checklist, AHJ permit, equipment schedule.
- **CEL row verification:** VX-140C at Excel row 18 in CEL-2025-Q2 Inverters tab — matches commissioning checklist citation.
- **CEL currency check:** CEL-2025-Q2 (04/30/2025) is current as of 07/14/2025; CEL-2025-Q3 not yet published; superseded CEL-2024-Q4 confirmed as superseded and not used.
- **Witness test spot-check:** Trip tests (OV/UV/OF/UF) all within certificate limits; anti-islanding 0.39–0.46 s < 2.0 s; enter service 301–304 s ≥ 300 s — all pass.
- **Hold-list cross-check:** Corwyn absent from SOC PTO-Hold Log, Abnormality Hold List, Standards Conflict Hold List, On-Hold Queue Report — no open condition.
- **Payment cross-check:** No open balance for PXA-2023-0629 in Construction WO Payment Ledger.
- **Date/signatory cross-check:** ISA 09/12/2024 (Whitcomb/Ferreira-Holt); witness test 07/08/2025 (Halbrook P.E./Rennick/Osei); AHJ 07/02/2025 (Achebe); PTO request 07/10/2025 (Ferreira-Holt) — all match source documents.
- **Placeholder check:** Zero underscore-placeholder sequences remain in the memo.

## Open Items / Limitations

- **Four matters under separate review** (§4) are not addressed. If any of those groups — SCADA/EMS Engineering, Distribution Protection Engineering, Meera Vellanki (Interconnection Studies), or Ivo Grantham (DER Planning Group) — communicates a condition to the SOC before 08/04/2025, PTO is subject to that condition.
- This memorandum is the reviewing engineer's determination on the in-scope record; it does not itself constitute the Company's written Permission to Operate, which the SOC issues.
- The determination is fixed to the record as of 07/14/2025; any document produced after that date is not reflected.

---
Files delivered (opened and parsed by the harness after the run):
- /filesystem/Corwyn_PTO_Memo.docx: Word document, 65 paragraphs, 1 tables, 15111 chars
- /filesystem/OpenProject:DER Program Backlog Review: text, 185 lines