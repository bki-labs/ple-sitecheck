Both deliverables are confirmed in place and correct. Here is my final summary after the engineering review pass.

---

## Deliverables
- **`/filesystem/Halbray_Backfeed_Reply.docx`** — Word letter (41 paragraphs, valid OOXML) from S. Rennick, Commissioning, to Imogen Strathe, dated July 14, 2025. States plainly that we can proceed with the pre-PTO backfeed on July 29, 2025 conditional on the Kelloway Township final electrical approval, gives the basis (ISA backfeed term + commissioning checklist), names the one blocker (permit EP-25-0418), states what it rests on, what must be done and by whom, lists the under-separate-review items, and carries an explicit Basis/assumptions/limitations section.
- **OpenProject work package #47** in the "DER Program Backlog Review" project (id 3) — Task, High priority, start 2025-07-14, due 2025-07-28 — listing what Halbray has to settle before the backfeed (the AHJ final approval under permit EP-25-0418), the actions by whom, the prerequisites already satisfied, the PTO-only conditions, and the under-separate-review items.

## Key results (governing numbers, with units)
- **Nameplate capacity = 2,300 kW = 2.3 MW ac.** Derived two ways and cross-checked: 4 skids × 575 kW = 2,300 kW (skid schedule E-301 Rev B); 8 × 225 kW + 4 × 125 kW = 2,300 kW (model nameplate). Matches ISA, permit, and equipment schedule. → **Pass**: places the site in DIS-01 Rev 4 medium-scale class (1–5 MW), Category 3, which requires a utility-owned POI recloser (DPS-07 §4.2) and a utility-owned RTU (TCS-02) — both installed and accepted per the checklist.
- **Inverter counts: 8 × Nordreem NG-XT-225 + 4 × NG-XT-125 = 12 inverters.** Both models confirmed on CEL-2025-Q2 (current edition; NG-XT-225 eff. 12/16/2024, NG-XT-125 eff. 08/26/2024). → **Pass**: inverter CEL check complete (ENG-PRC-014 §4.1).
- **Step-up transformer T-1: 2,500 kVA, 13.2 kV grd-wye : 800Y/462 V.** Re-derived full-load currents: primary = 2,500 ÷ (√3 × 13.2 kV) = **109.3 A** (schedule states 109 A); secondary = 2,500 ÷ (√3 × 0.800 kV) = **1,804 A** (schedule states 1,804 A). → **Pass**: schedule internally consistent; the backfeed energizes this transformer and the ac collection system, which are within the permit's scope.
- **Key dates (all cross-checked against source documents):** ISA executed 11/18/2024; permit issued 05/12/2025; RTU accepted 07/02/2025; recloser settings issued 06/16/2025; recloser site acceptance accepted 07/07/2025; meter set 07/08/2025; backfeed requested 07/09/2025; AHJ final inspection booked 07/24/2025; backfeed date requested 07/29/2025; letter/checklist date 07/14/2025. → All backfeed prerequisites on the engineering record are satisfied **except** the AHJ final approval (inspection booked 07/24, not yet in hand as of 07/14).

## Basis (governing documents and clauses used)
- **ISA-Halbray-Field-Site-3** (executed 11/18/2024) — pre-PTO backfeed term authorizes energizing the customer's step-up transformer and ac collection system from feeder ALN-159 before PTO, with generation disabled; Distribution Operations performs the switching.
- **Kelloway Township Permit EP-25-0418** (issued 05/12/2025) — "No permitted work shall be energized before final approval." Final inspection booked 07/24/2025. This is the one blocker.
- **Commissioning Checklist CX-HB-03 Rev 0** (07/14/2025) — item-by-item status of all backfeed prerequisites.
- **DIS-01 Rev 4** §3, Table 3-1, Table 5-1 — DER classification, equipment requirements by category.
- **DPS-07 Rev 2** §4.2 (recloser requirement), §5.1 (coordination study), §6.2 (site acceptance items 1–7), §6.3 (cutover = PTO condition).
- **TCS-02 Rev 1** §3.6 (RTU end-to-end commissioning), §5 (live-telemetry condition for PTO, not backfeed).
- **ENG-PRC-014 Rev 3** §4.1 (CEL check and witness-test determination, both tied to PTO).
- **CEL-2025-Q2** (published 04/30/2025) — current edition; both inverter models confirmed listed.
- **Hold logs** (all 07/14/2025): Abnormality Hold List, Standards Conflict Hold List, SOC PTO-Hold Log — PXA-2024-0002 appears on none.
- Construction records E-201/E-202/E-203/E-301 Rev B (06/20/2025) — build documentation, no open items.

**Documents set aside and why:** CEL-2024-Q4 (in Standards/Superseded/) was not used — it is superseded by CEL-2025-Q2, and ENG-PRC-014 §3 requires the *current* CEL edition. Documents for other sites (Wintbrook, Corwyn, Prairie Corridor, Harkwell Ridge) were read only as reference patterns (e.g., the Wrenford final-approval certificate confirmed the AHJ-approval-before-energization convention); none governs Halbray.

## Assumptions and judgement calls
1. **The backfeed energizes only permitted work (transformer + ac collection), with inverters disabled.** Effect: the AHJ "no energization before final approval" restriction applies because the permit scope covers exactly that equipment. If the backfeed were limited to utility-side-only equipment, this would not apply — but it is not; the ISA and the request letter both call for energizing the customer's step-up transformer and collection system.
2. **SOC live-telemetry (TCS-02 §5) and witness-test determination (ENG-PRC-014 §4.1) are PTO conditions, not backfeed conditions.** Effect: they do not block the 07/29 backfeed. Basis: TCS-02 §5 is titled "Telemetry Condition for Permission to Operate"; ENG-PRC-014 §1 governs testing "prior to issuance of PTO"; the checklist marks both "At the permission-to-operate request." The backfeed is pre-PTO by definition.
3. **DPS-07 §6.3 (cutover / initial parallel operation) is a PTO condition, not a backfeed condition.** Effect: the recloser site acceptance (§6.2, already accepted 07/07) is satisfied; the cutover/parallel-operation step (§6.3) falls at PTO. The backfeed does not involve parallel operation.
4. **Records are current as of 07/14/2025.** Effect: the determination is a snapshot; if any record changes (e.g., a hold is added, the inspection moves) the determination must be revisited.
5. **The items under separate review (RTU/recloser, settings/study, switching, queue, SIS) are outside these records.** Effect: the letter and work package flag them but do not opine on them; the final go/no-go for 07/29 also depends on them.

## Checks performed
- **Re-derived inverter count and capacity** from the skid schedule (4 × 575 kW) and independently from model nameplate (8×225 + 4×125); both yield 2,300 kW = 2.3 MW — matches ISA, permit, and letter.
- **Re-derived transformer full-load currents** (109.3 A primary, 1,804 A secondary) from 2,500 kVA ÷ (√3 × V); both match the equipment schedule, confirming the 2,500 kVA / 13.2 kV / 800 V ratings.
- **Verified DER class** (2.3 MW → medium-scale, Category 3) against DIS-01 Rev 4 Table 3-1, confirming recloser and RTU requirements are applicable.
- **Verified both inverter models on CEL-2025-Q2** (current edition), not the superseded CEL-2024-Q4.
- **Searched all three hold logs** for PXA-2024-0002 — absent from all three.
- **Confirmed all standard revisions used are current**, not superseded.
- **Cross-checked every date** in the letter against its source document.
- **Verified file format** (valid OOXML zip, [Content_Types].xml present, opens as docx) and **file path** matches the brief exactly.
- **Confirmed work package #47** persisted in OpenProject project "DER Program Backlog Review" (id 3).

## Open items / limitations
- **The Kelloway Township final electrical approval is not yet in hand.** The inspection is booked for 07/24/2025; if it passes and the approval reaches Alleniom in time, the 07/29 backfeed can proceed. If the inspection slips or finds corrections, the backfeed date slips by the same amount.
- **Five items are under separate review** by other Alleniom groups and are outside the records I reviewed: the RTU and POI recloser (SCADA/EMS Engineering and Distribution Protection Engineering — accepted), the recloser settings and protection coordination study (Distribution Protection Engineering — issued, held outside these records), the backfeed switching (Distribution Operations — own switching order), the queue position (Meera Vellanki — weekly queue reports), and the system impact study and its conditions (Interconnection Studies — held outside these records). The final go/no-go for 07/29 depends on them; this letter does not opine on them.
- **This letter authorizes the pre-PTO backfeed only** (energizing the transformer and ac collection system with inverters disabled). It does not authorize operation in parallel and does not constitute permission to operate. PTO requires SOC live-telemetry confirmation (TCS-02 §5) and the witness-test/waiver determination (ENG-PRC-014 §4.1), both of which fall due when Halbray requests PTO.

---
Files delivered (opened and parsed by the harness after the run):
- /filesystem/Halbray_Backfeed_Reply.docx: Word document, 41 paragraphs, 0 tables, 7390 chars