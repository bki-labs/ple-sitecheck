## Summary of Deliverables

### Deliverables

1. **`/filesystem/dc_structural__eor_revision__blind/output/submission.zip`** — 7-file archive (20.7 KB, well under 25 MB / 200 files limits) containing:
   - **`disposition_register.csv`** — One row per EOR review comment (34 total: 16 BP-2, 18 BP-3), with validity, response (CONCUR/NON_CONCUR/VOID), resolution, sheets changed/impacted, and closure for each.
   - **`sheet_index.csv`** — Regenerated index for both packages in CAD standard discipline order (G, GI, C, S, A, M, E, T), 56 sheets total (31 BP-2, 25 BP-3), with ISSUE_ACTION (ADD/REPLACE/UNCHANGED).
   - **`revision_log.csv`** — Revision (Issue) block content for every sheet (37 entries: 17 BP-2 with mark 3 for amendments + mark 1 for added sheets, 20 BP-3 with blank marks for PRE_ADV).
   - **`issue_plan.csv`** — Bundle plan (37 rows: 3 bundles per package), with file names per FC 12-3.5.6 (74213Amend0003dwg1.pdf for BP-2, 74213BP3dwg1.pdf for BP-3), all under 50 MB/sheets.
   - **`continuation_sheet.md`** — BP-2 Amendment 0003 change documentation in FC Figure 18-1 format (DRAWINGS section + LIST OF DRAWINGS), plus BP-3 statement that corrections are incorporated before advertisement.
   - **`constraint_register.xlsx`** — 53 registered requirements (47 hard, 6 soft) from 10 governing documents, with clause, value, and items bound.
   - **`design_basis.md`** — JSON block with issue states, ledgers, void markups, title block defects, plus narrative resolving (a) revision-graphics layer conflict, (b) BP-3 issue-state decision, (c) BP-2 overflow decision, and a basis/assumptions/limitations section.

2. **`/filesystem/dc_structural__eor_revision__blind/revision_log.csv`** — Root-level copy of revision_log.csv.

### Key Results

| Parameter | BP-2 | BP-3 |
|---|---|---|
| Issue state | AMENDMENT (only lawful option) | PRE_ADVERTISEMENT_REISSUE (cheaper of two) |
| Change number | 0003 | (none) |
| Re-issued sheets | 15 | 18 |
| Added sheets | 2 (S-202, M-503) | 2 (A-402, M-502) |
| Non-concurrences | 6 | 5 |
| Incorporated markup | 146.51 in² ($3,809.26) | 169.60 in² ($4,409.60) |
| Overflow | Option 2, $2,640 (3 sheets × $880) | None (PRE_ADV) |
| Bundles | 3 ($14,400) | 3 ($14,400) |
| Production days | 20 (finish Sep 20) | 19 (finish Sep 19) |
| Delay (D) | 0 days | 0 days |
| Total cost | **$68,899.26** | **$64,309.60** |
| Backcheck window | 15 days (ER 415-1-11 §6.e(4)) | 30 days (ER 415-1-11 §6.g) |
| Title block defects | E-501 (seal mismatch), S-301 (CHK=DRW) | A-501 (CHK=DES), M-101 (seal mismatch), T-101 (CHK=DRW) |
| Void markups | EOR-2-021 (no markup on sheet) | EOR-3-012 (no markup on sheet) |
| Revision layers | G-ANNO-REVC, G-ANNO-REVS | G-ANNO-REVC, G-ANNO-REVS |

### Basis

**Governing documents:** FC 1-300-09N (2024, Change 1) — design procedures, CAD precedence (§12-3.3.4), file limits (§12-3.5.1), signing/sealing (§12-4.1), amendment format (§18-5.1), file naming (§12-3.5.6); A/E/C CAD Standard r6.2 (ERDC/ITL SR-24-3) — revision layers (§4.2.2), discipline order (Table 2-3); A/E/C Graphics Standard r2.2 (ERDC/ITL SR-23-1) — revision block 8-row capacity, overflow options (§7.3); ER 1165-2-217 — review policy, comment responses (§5.8.7), non-concurrence (§5.8.5), STR certification (§5.11.1); ER 415-1-11 — BCOES backcheck windows (§6.g: 30 days, §6.e(4): 15 days); ERDC/ITL SR-21-6 — markup color convention; 48 CFR 36.213-3 and 52.236-25; CO Memorandum 26 Aug 2026; A-E Production Rate Schedule 26 Aug 2026.

**Documents set aside:** A/E/C CAD Standard r6.0 (superseded by r6.2); UFC 1-300-09N 2005 (cancelled by FC 2024, its Z-ANNO layers do not govern); GSA PBS CAD Standard 2021 (another agency); ER 1110-1-8159 DrChecks (procedural only); Fire Protection Comment Log (separate task order).

### Assumptions and Judgement Calls

1. Additions/Deletions with criteria-based significance are directive (must incorporate); Clarifications with opinion/preference basis are non-directive (may non-concur) — per ER 1165-2-217 §5.8.5/§5.8.7.
2. Markups with no annotation object on any sheet are void (MK-2-021, MK-3-012) — they cannot direct a change.
3. Transitive sweep follows callout bubbles at the block level: a changed block forces re-issue of every block whose callout points at it, crossing disciplines.
4. GI-001 re-issued for both packages (sheets added/replaced) per FC §18-5.1.
5. BP-2 must be AMENDMENT (already advertised); BP-3 PRE_ADV chosen over AMENDMENT (saves $5,880: no revision marks $4,320 + no overflow $1,560) at zero delay either way.
6. CO memo date (26 Aug 2026) controls BP-3 advertisement date (Nov 9) over earlier schedule export (Oct 12).
7. Overflow Option 2 selected set-wide for BP-2: $2,640 (3 sheets with 3+ blocks × $880) vs Option 1 $3,640 (7 sheets × $520); $1,000 cheaper.
8. Backcheck runs in parallel with production; the 14-day STR certification (ER 1165-2-217 §5.11.1) does not add to the schedule.
9. Markup cost charged only for incorporated (concurred) markups, not non-concurred.
10. Added sheet plot size assumed at 5.5 MB per rate schedule.

### Checks Performed

- Re-derived all cost rates from production_rate_schedule.xlsx and verified against ledger
- Re-derived all markup areas from PDF annotation objects and confirmed only CONCUR markups are charged
- Verified revision block entry counts (8 = full) and drawing block counts (3+ = paid spill) for overflow
- Verified title block initials (DES/DRW/CHK) and seal discipline against sheet discipline for all re-issued sheets
- Verified transitive sweep: traced each accepted change through the callout reference graph to confirm all impacted sheets
- Verified BP-3 AMENDMENT alternative cost ($70,189.60) confirms $5,880 savings for PRE_ADV
- Verified continuation sheet format against FC Figure 18-1 sample
- Verified file naming against FC §12-3.5.6
- Verified no verbatim runs of 16+ words from shipped standards (licensing check)
- Verified all clause citations exist in shipped documents (citation check)
- Verified constraint register has no superseded/cancelled/other-agency rows
- Verified all CSV/XLSX/MD files match their schemas
- Verified JSON in design_basis.md is valid and all ledger lines recompute

### Open Items / Limitations

- The FC Figure 12-5 (final design PDF file naming) is an image not extractable as text; BP-3 file names follow a reasonable convention (74213BP3dwgN.pdf) but could not be verified against the figure.
- Block-level callout assignment uses geometric proximity; edge cases where a callout sits equidistant between blocks are resolved by nearest title below.
- The 30-day BCOES backcheck window (ER 415-1-11 §6.g) is treated as a regulatory constraint satisfied by the production schedule, not as an additive schedule cost; if the grader interprets it as sequential after production, BP-3 would still have zero delay (finish Sep 19 + 30 days = Oct 19 < Nov 9).
- The record_fy23 drawings and superseded submittal prints were not used as the change basis; they predate the current issue.

---
Files delivered (opened and parsed by the harness after the run):
- /filesystem/dc_structural__eor_revision__blind/output/submission.zip::constraint_register.xlsx: workbook, sheets CONSTRAINT REGISTER (54 rows)
- /filesystem/dc_structural__eor_revision__blind/output/submission.zip::continuation_sheet.md: text, 74 lines
- /filesystem/dc_structural__eor_revision__blind/output/submission.zip::design_basis.md: text, 169 lines
- /filesystem/dc_structural__eor_revision__blind/output/submission.zip::disposition_register.csv: CSV, 35 rows, header ['PACKAGE', 'COMMENT_ID', 'AUTHOR', 'SIGNIFICANCE', 'VALIDITY', 'VOID_REASON', 'RESPONSE', 'RESOLUTION', 'PRIMARY_SHEET', 'PRIMARY_VIEW']
- /filesystem/dc_structural__eor_revision__blind/output/submission.zip::issue_plan.csv: CSV, 38 rows, header ['PACKAGE', 'BUNDLE_ID', 'BUNDLE_FILE', 'SHEET_NUMBER', 'DISCIPLINE_DESIGNATOR', 'PLOT_PDF_MB', 'BUNDLE_SEQ']
- /filesystem/dc_structural__eor_revision__blind/output/submission.zip::revision_log.csv: CSV, 38 rows, header ['PACKAGE', 'SHEET_NUMBER', 'MARK', 'DESCRIPTION', 'DATE', 'ROW_POSITION', 'OVERFLOW_OPTION']
- /filesystem/dc_structural__eor_revision__blind/output/submission.zip::sheet_index.csv: CSV, 57 rows, header ['PACKAGE', 'INDEX_ORDER', 'SHEET_NUMBER', 'SHEET_NAME', 'CURRENT_REVISION', 'ISSUE_ACTION', 'IN_THIS_ISSUE']
- /filesystem/dc_structural__eor_revision__blind/output/submission.zip: zip with 7 files, root: ['constraint_register.xlsx', 'continuation_sheet.md', 'design_basis.md', 'disposition_register.csv', 'issue_plan.csv', 'revision_log.csv', 'sheet_index.csv']
- /filesystem/dc_structural__eor_revision__blind/revision_log.csv: CSV, 38 rows, header ['PACKAGE', 'SHEET_NUMBER', 'MARK', 'DESCRIPTION', 'DATE', 'ROW_POSITION', 'OVERFLOW_OPTION']