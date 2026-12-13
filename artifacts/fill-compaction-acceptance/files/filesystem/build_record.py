#!/usr/bin/env python3
"""Build the Materials Acceptance Record from the Thelbridge template, preserving house format."""
import shutil
from copy import deepcopy
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph
from docx.enum.text import WD_ALIGN_PARAGRAPH

TEMPLATE = "Thelbridge_Materials_Acceptance_Record_TEMPLATE.docx"
OUT = "Thelbridge_Materials_Acceptance_Fill_Compaction_2026-0708.docx"

shutil.copyfile(TEMPLATE, OUT)
doc = Document(OUT)

BODY_FONT = "Calibri"
BODY_PT = 10

def clear_runs(p):
    for r in list(p.runs):
        r._r.getparent().remove(r._r)

def set_label_value(p, label, value):
    """Rebuild a To/From/Date/Subject line: bold 'Label:\\t' + normal value."""
    clear_runs(p)
    rl = p.add_run(label + ":\t")
    rl.font.name = BODY_FONT
    rl.font.size = Pt(BODY_PT)
    rl.font.bold = True
    rv = p.add_run(value)
    rv.font.name = BODY_FONT
    rv.font.size = Pt(BODY_PT)

def add_para_after(ref_para, text, bold=False, size=BODY_PT, italic=False):
    new_p = OxmlElement("w:p")
    ref_para._p.addnext(new_p)
    new_para = Paragraph(new_p, ref_para._parent)
    if text != "":
        run = new_para.add_run(text)
        run.font.name = BODY_FONT
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.italic = italic
    return new_para

def set_table_borders(tbl):
    tblPr = tbl._tbl.find(qn("w:tblPr"))
    if tblPr is None:
        tblPr = OxmlElement("w:tblPr")
        tbl._tbl.insert(0, tblPr)
    for old in tblPr.findall(qn("w:tblBorders")):
        tblPr.remove(old)
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement("w:" + edge)
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), "4")
        e.set(qn("w:space"), "0")
        e.set(qn("w:color"), "000000")
        borders.append(e)
    tblPr.append(borders)

def fill_section(heading_para, placeholder_para, blocks):
    """blocks: list of dicts: {t:text, bold:bool, italic:bool} or {table:rows, col_widths, font_pt, header}."""
    cursor = heading_para
    for b in blocks:
        if "table" in b:
            rows = b["table"]
            nrows = len(rows); ncols = len(rows[0])
            tbl = doc.add_table(rows=nrows, cols=ncols)
            set_table_borders(tbl)
            tbl.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for i, rowdata in enumerate(rows):
                for j, celltext in enumerate(rowdata):
                    c = tbl.cell(i, j)
                    cp = c.paragraphs[0]
                    clear_runs(cp)
                    run = cp.add_run(str(celltext))
                    run.font.name = BODY_FONT
                    run.font.size = Pt(b.get("font_pt", 9))
                    if b.get("header", True) and i == 0:
                        run.font.bold = True
                    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            if "col_widths" in b:
                widths = b["col_widths"]
                for j, w in enumerate(widths):
                    for i in range(nrows):
                        tbl.cell(i, j).width = Inches(w)
                # force fixed layout so LibreOffice/Word honor the widths
                tbl.autofit = False
                tblPr = tbl._tbl.find(qn("w:tblPr"))
                if tblPr is not None:
                    for old in tblPr.findall(qn("w:tblLayout")):
                        tblPr.remove(old)
                    layout = OxmlElement("w:tblLayout")
                    layout.set(qn("w:type"), "fixed")
                    tblPr.append(layout)
                grid = tbl._tbl.find(qn("w:tblGrid"))
                if grid is not None:
                    gcols = grid.findall(qn("w:gridCol"))
                    if len(gcols) == len(widths):
                        for gc, w in zip(gcols, widths):
                            gc.set(qn("w:w"), str(int(round(w * 1440))))
                            gc.set(qn("w:type"), "dxa")
            # move the table from the end of the body to immediately after the cursor paragraph
            tbl._tbl.getparent().remove(tbl._tbl)
            cursor._p.addnext(tbl._tbl)
            # add a fresh empty paragraph after the table to continue chaining
            new_p = OxmlElement("w:p")
            tbl._tbl.addnext(new_p)
            cursor = Paragraph(new_p, cursor._parent)
        else:
            cursor = add_para_after(cursor, b.get("t", ""), bold=b.get("bold", False),
                                   size=b.get("size", BODY_PT), italic=b.get("italic", False))
    # remove placeholder
    placeholder_para._p.getparent().remove(placeholder_para._p)
paras = doc.paragraphs
# paras[0..2] = company / address / title  (keep)
# paras[3..6] = To / From / Date / Subject
# paras[7]   = "1.  PURPOSE"  (heading)
# paras[8]   = placeholder body  (replace)
# paras[10]  = "2.  DOCUMENTS REVIEWED" ; paras[11] placeholder
# paras[13]  = "3.  BASIS OF REVIEW" ; paras[14] placeholder
# paras[16]  = "4.  FINDINGS" ; paras[17] placeholder
# paras[19]  = "5.  CONCLUSION AND RECOMMENDATION" ; paras[20] placeholder
# paras[23..26] = Name / Title / company / Date

# ---- Header To/From/Date/Subject ----
set_label_value(paras[3], "To",
    "Rachel Marlbeck, Thornbury State University \u2013 Office of Capital Programs (Owner)")
set_label_value(paras[4], "From",
    "Karen Tarbray, Thelbridge Project Management Services \u2013 Materials / QA Reviewer (Owner\u2019s Representative)")
set_label_value(paras[5], "Date", "07/16/2026")
set_label_value(paras[6], "Subject",
    "Materials Acceptance \u2013 Slab-on-Grade Fill Compaction, Block A (Field Density Report SF-26-0708) \u2013 Verification Register Item 054 \u2013 REJECTED")

# ================= SECTION 1: PURPOSE =================
purpose_blocks = [
    {"t": "This Materials Acceptance Record closes Verification Register Item 054 (Discipline: Materials; Category: Materials; raised 07/09/2026 by K. Tarbray, Thelbridge; required by 07/20/2026) for the Birchwood Village Expansion Program \u2013 Package A. The register item directs: \u201cAccept or reject slab-on-grade fill compaction Tests FD-14 through FD-17 (Field Density Report SF-26-0708, ASTM D6938 nuclear gauge, tests 07/08/2026, report 07/09/2026). Compaction requirement per Spec 31 20 00 Article 3.4.B. Verify that the field density results are evaluated against the appropriate laboratory reference compaction standard for this fill.\u201d"},
    {"t": "This record determines whether the slab-on-grade structural fill placed in the Block A slab-on-grade pad (Fill Placement Record RB-FPR-BA-2026; Field Density Report SF-26-0708) is accepted or rejected as the prepared subgrade beneath the slab-on-grade, evaluated against Specification Section 31 20 00, Earth Moving, Rev.3. The determination is REJECTED. The record also states the acceptance basis applied, the limits that basis produces, what in the project record establishes that basis for this fill, whether the testing and reporting are sufficient to support the determination, and what must be in hand before any construction is placed on this fill."},
    {"t": "Distribution: Owner (Thornbury State University \u2013 Office of Capital Programs); Owner\u2019s Representative (Thelbridge Project Management Services); Contractor (Rowan Bay Constructors, Inc.); Structural Engineer of Record (Calloway Braddock Structural Engineers, LLC); Testing Laboratory (Vantree Materials Testing, LLC) \u2013 for file 26-0708-A.", "italic": True},
]
fill_section(paras[7], paras[8], purpose_blocks)

# ================= SECTION 2: DOCUMENTS REVIEWED =================
docs = [
    "1. Thelbridge Verification Register \u2013 Package A, Item 054 (open, raised 07/09/2026; required by 07/20/2026), and related Items 012 (closed 09/22/2025) and 027 (closed 03/13/2026).",
    "2. Specification Section 31 20 00, Earth Moving, Rev.3, issued 03/06/2026 (Calloway Braddock Structural Engineers, LLC; G. Nash, PE, OH PE #E-63421). 6 pp.",
    "3. Field Density Report SF-26-0708, Vantree Materials Testing, LLC, tested 07/08/2026, issued 07/09/2026, sealed by Talia Brennard, PE. 2 pp.",
    "4. Laboratory Compaction Characteristics \u2013 Modified Proctor, ASTM D1557 Method C, Report VMT-25-0918-P04, Vantree Materials Testing, LLC, dated 09/18/2025 (Larchwood Pit \u2013 Package A structural fill; Sample LWP-PA-SF-2025-01). 4 pp.",
    "5. Laboratory Compaction Characteristics \u2013 Standard Proctor, ASTM D698 Method A, Report VMT-2024-0403-P1B, Vantree Materials Testing, LLC, dated 04/03/2024 (Wexford Ridge Borrow \u2013 Phase 1 source characterization). 3 pp.",
    "6. Fill Placement and Grading Records \u2013 Block A Slab-on-Grade, Record No. RB-FPR-BA-2026, Rowan Bay Constructors, Inc., record period 06/22/2026\u201307/08/2026, signed by M. Whitfield, Superintendent, 07/09/2026.",
    "7. Geotechnical Investigation Report, Package A, Rev.2 (Kelbrook Geotechnical; KGI-2024-0417 Rev.2) \u2013 design context for engineered fill and the compaction/moisture-window requirement (Section 9.5).",
    "8. Pour-Readiness Notification, Level-3 placement 07/22/2026, S. Kendrow (Rowan Bay) to A. Vance (Thelbridge), 07/14/2026 \u2013 downstream hold-point context that relies on SF-26-0708.",
]
doc_blocks = [{"t": d} for d in docs]
fill_section(paras[10], paras[11], doc_blocks)

# ================= SECTION 3: BASIS OF REVIEW =================
basis_blocks = [
    {"t": "Governing specification. Section 31 20 00, Earth Moving, Rev.3 (issued 03/06/2026; supersedes Rev.2). The following articles govern this determination:"},
    {"t": "\u2022 Art. 1.2.A.2 \u2013 ASTM D1557 (Modified Proctor) is the governing laboratory reference for Package A structural fill; Art. 1.2.A.1 \u2013 ASTM D698 (Standard Proctor) is cited for \u201chistorical borrow characterization only; not the acceptance basis for Package A structural fill.\u201d"},
    {"t": "\u2022 Art. 1.4.C (Placed-Material Correspondence) \u2013 the maximum dry density and optimum moisture content used as acceptance denominators shall be those from ASTM D1557 Method C on the material actually placed; a new D1557 test is required for any materially different material."},
    {"t": "\u2022 Art. 2.1 (Structural Fill) \u2013 SM or SW-SM, \u226412% passing the No. 200 sieve, PI \u22646; Art. 2.1.D \u2013 the D1557 Method C values are the denominators against which Art. 3.4.B is evaluated."},
    {"t": "\u2022 Art. 3.4.B (Acceptance Criteria) \u2013 dry density \u2265 95% of the D1557 Method C maximum dry density AND moisture content within \u22121% to +2% of the D1557 optimum moisture; both criteria must be satisfied at each test location; field density per ASTM D6938 (nuclear gauge, direct transmission) at one test per 5,000 sf per lift."},
    {"t": "\u2022 Art. 3.4.C (Failing Tests) \u2013 rework (scarify, moisture-condition, recompact, or remove and replace) and retest; both criteria must be satisfied on retest; Art. 3.4.C.3 \u2013 isolated failing tests may not be averaged with passing tests."},
    {"t": "\u2022 Art. 3.4.D (Interpretation) \u2013 no test location shall be accepted on density alone or on moisture alone; both criteria must be independently satisfied."},
    {"t": "\u2022 Art. 3.7.A.1 (Frequency) \u2013 one ASTM D6938 test per 5,000 sf per lift, and not fewer than three tests per lift regardless of lift area."},
    {"t": "\u2022 Art. 3.7.B (Reporting) \u2013 each report shall identify the D1557 Method C denominators, measured dry density, measured moisture, percent compaction, moisture deviation from optimum, and an accept/reject disposition against Art. 3.4.B."},
    {"t": "\u2022 Art. 1.6.B / 3.7.C \u2013 no lift is placed until the preceding lift is tested and accepted; non-conforming work is reworked per Art. 3.4.C before any additional lift. Art. 3.8 \u2013 protect accepted fill until covered by permanent construction."},
    {"t": "Basis of acceptance applied. The acceptance denominators for this fill are the ASTM D1557 Method C values for the placed Larchwood Pit Package A structural fill, Vantree Report VMT-25-0918-P04 (09/18/2025): maximum dry density \u03b3d,max = 128.4 pcf; optimum moisture content wopt = 9.2%."},
    {"t": "Limits this basis produces (Art. 3.4.B):"},
    {"t": "\u2022 Density criterion: in-place dry density \u2265 95% \u00d7 128.4 = 122.0 pcf at every test location."},
    {"t": "\u2022 Moisture criterion: in-place moisture content within 9.2% \u22121% to +2% = 8.2% to 11.2% at every test location."},
    {"t": "\u2022 Both criteria must be independently satisfied at each test location (Art. 3.4.D); failing tests cannot be averaged (Art. 3.4.C.3)."},
    {"t": "\u2022 Test frequency for the 11,400 sf pad: one test per 5,000 sf \u2192 3 tests, and not fewer than 3 per lift (Art. 3.7.A.1); Lift 6 was tested with four (4) tests (FD-14 to FD-17), satisfying frequency."},
    {"t": "What in the record establishes that basis for this fill. The D1557 basis for this fill is established by four concordant records:"},
    {"t": "\u2022 Specification 31 20 00 Rev.3, Arts. 1.2, 1.4.C, 2.1 and 3.4.B/D \u2013 the D1557 mandate and the dual acceptance criteria."},
    {"t": "\u2022 Vantree Report VMT-25-0918-P04 (09/18/2025), p.3 (Result Summary) and p.4 (Notes): \u201cThe reported maximum dry density of 128.4 pcf and optimum moisture content of 9.2% constitute the laboratory reference values for percent-compaction determinations on Package A structural fill placed from the Larchwood Pit source. This result supersedes any earlier Proctor result for structural fill on Package A. Field compaction acceptance shall be evaluated against these values in accordance with Specification Section 31 20 00, Article 3.4.B.\u201d"},
    {"t": "\u2022 Verification Register Item 012 (closed 09/22/2025) \u2013 the D1557 result received and on file as the governing density/optimum moisture for Package A structural fill; Item 027 (closed 03/13/2026) \u2013 confirmed both density and moisture criteria bind independently under Art. 3.4.B."},
    {"t": "\u2022 Fill Placement Record RB-FPR-BA-2026 (Cover) \u2013 the Contractor\u2019s own log carries \u201cGoverning Proctor reference = Vantree Materials Testing Report VMT-25-0918-P04, ASTM D1557 Method C, \u03b3d,max = 128.4 pcf, wopt = 9.2%\u201d and \u201cCompaction acceptance basis = Specification Section 31 20 00, Article 3.4.B,\u201d with the borrow identified as the stockpile north of Block C (approved for reuse per RFI 079). This ties the material actually placed to the D1557 curve of record."},
    {"t": "Assumptions and limitations of this review.", "bold": True},
    {"t": "1. Measured values taken at face value. The four measured dry densities and moistures reported in SF-26-0708 were used as reported; they were not independently re-measured or re-read for this review. The rejection rests on the governing laboratory basis and the dual density/moisture criteria and holds even if the raw nuclear-gauge readings are accepted as recorded."},
    {"t": "2. Placed-material correspondence assumed from the placement log. The D1557 sample (LWP-PA-SF-2025-01) is identified in VMT-25-0918-P04 as the Larchwood Pit source, while the placement log identifies the borrow as the stockpile north of Block C (approved for reuse per RFI 079). The review accepts the log\u2019s statement that the governing Proctor for this fill is VMT-25-0918-P04; it does not independently verify, by gradation or Atterberg testing at the time of placement, that the placed material matches that D1557 sample. This is why confirmation of placed-material correspondence is required as action (c) before acceptance."},
    {"t": "3. Scope limited to Lift 6 and to SF-26-0708. This review addresses Field Density Report SF-26-0708 (Lift 6, tests FD-14 to FD-17) only, as scoped by Register Item 054. The lift-by-lift field density reports for Lifts 1\u20135 (FDR-BA-01 to FDR-BA-05) were not reviewed under this item; their Proctor basis and dual-criteria compliance are unconfirmed and are flagged as action (d)."},
    {"t": "4. Scope limited to compaction acceptance. This record addresses only the density and moisture acceptance of the fill under Section 31 20 00 Article 3.4.B. It does not address slab-on-grade bearing capacity, total/differential settlement (Article 3.6), or the capillary break/drainage course (Article 2.3), which are governed by other sections and other verification items."},
    {"t": "5. Units. Dry densities in pcf (lb/ft\u00b3); moisture contents in percent of dry weight; percent compaction dimensionless (in-place dry density \u00f7 laboratory maximum dry density \u00d7 100); elevations in feet on the project datum."},
    {"t": "6. Documentary review only. This is a review of records on file; no site visit, gauge re-read, or retest was performed by the reviewer. Acceptance of the fill, and release for construction on it, is contingent on the actions in Section 5."},
]
fill_section(paras[13], paras[14], basis_blocks)

# ================= SECTION 4: FINDINGS =================
findings_blocks = [
    {"t": "Finding 1 \u2013 Scope of the report. Field Density Report SF-26-0708 (p.1) reports in-place dry density and moisture for four ASTM D6938 nuclear-gauge tests (FD-14 to FD-17) on Lift 6 of the Block A slab-on-grade fill, all at El. 748.6, tested 07/08/2026, issued 07/09/2026, sealed by Talia Brennard, PE. The fill is described as \u201cBlock A slab-on-grade fill\u201d placed in ~8-in loose lifts and compacted with a smooth-drum vibratory roller with pneumatic follow-pass."},
    {"t": "Finding 2 \u2013 Wrong laboratory reference used. SF-26-0708 (p.1, \u00a73 Reference Proctor) reports percent compaction against ASTM D698 Method A, \u03b3d,max = 118.6 pcf, wopt = 12.1%, \u201cCurve of Record: Vantree Report VMT-2024-0403-P1B (dated 04/03/2024).\u201d This is the wrong reference on three independent grounds: (a) Spec 31 20 00 Art. 1.2.A.1 states D698 is \u201cfor historical borrow characterization only; not the acceptance basis for Package A structural fill,\u201d and Art. 1.2.A.2 makes D1557 the governing reference; (b) VMT-2024-0403-P1B (p.1) is a \u201cPhase 1 off-site borrow source characterization\u201d of the Wexford Ridge Borrow \u2013 a reddish-brown CL-ML silty clay, 68% passing the No. 200 sieve, PI = 11 \u2013 which is neither the placed material nor an acceptable structural fill under Art. 2.1 (\u226412% passing No. 200, PI \u22646); and (c) VMT-25-0918-P04 (p.3\u20134) states it \u201csupersedes any earlier Proctor result for structural fill on Package A\u201d and that \u201cfield compaction acceptance shall be evaluated against these values.\u201d"},
    {"t": "Finding 3 \u2013 Correct denominators for this fill. The governing denominators are those of VMT-25-0918-P04 (D1557 Method C, Larchwood Pit Package A structural fill): \u03b3d,max = 128.4 pcf, wopt = 9.2%. This basis is established for this fill by the placement log (RB-FPR-BA-2026, Cover) and by Register Items 012 and 027 (see Section 3). The limits it produces are: dry density \u2265 122.0 pcf; moisture 8.2%\u201311.2%; both at each test location."},
    {"t": "Finding 4 \u2013 Reported test data. SF-26-0708 (pp.1\u20132) reports: FD-14 (Grid B-3) 124.8 pcf, 6.1%; FD-15 (Grid D-5) 123.5 pcf, 9.8%; FD-16 (Grid F-4) 122.9 pcf, 10.4%; FD-17 (Grid G-2) 126.1 pcf, 5.8%. The report\u2019s tabulated \u201c% Compaction\u201d (105.2, 104.1, 103.6, 106.3) and its \u201cDensity Pass/Fail = PASS\u201d were computed against the D698 MDD of 118.6 pcf, not the D1557 MDD of 128.4 pcf."},
    {"t": "Finding 5 \u2013 Re-evaluation against the governing D1557 basis. Recomputing each test against \u03b3d,max = 128.4 pcf and wopt = 9.2% (Art. 3.4.B; density floor 122.0 pcf; moisture window 8.2%\u201311.2%):"},
    {"t": "  \u2022 FD-14 (B-3): % compaction = 124.8 / 128.4 = 97.2% (\u2265 95% \u2192 density PASS); moisture 6.1% < 8.2% \u2192 moisture FAIL \u2192 location REJECT."},
    {"t": "  \u2022 FD-15 (D-5): 123.5 / 128.4 = 96.2% (density PASS); 9.8% within 8.2%\u201311.2% (moisture PASS) \u2192 location ACCEPT."},
    {"t": "  \u2022 FD-16 (F-4): 122.9 / 128.4 = 95.7% (density PASS); 10.4% within 8.2%\u201311.2% (moisture PASS) \u2192 location ACCEPT."},
    {"t": "  \u2022 FD-17 (G-2): 126.1 / 128.4 = 98.2% (density PASS); 5.8% < 8.2% \u2192 moisture FAIL \u2192 location REJECT."},
    {"t": "Two of four locations (FD-14 and FD-17) fail the moisture criterion; the fill is under-conditioned (dry) at those locations. The summary table below restates the four tests on the governing basis (all density values meet the 122.0 pcf floor; the failure is the moisture criterion)."},
    {"t": "Table 1 \u2013 Re-evaluation of SF-26-0708 tests on the governing D1557 basis (VMT-25-0918-P04; \u03b3d,max = 128.4 pcf, wopt = 9.2%).", "bold": True},
    {"table": [
        ["Test (Grid)", "Dry density (pcf)", "Moisture (%)", "% Compaction (D1557)", "Density \u2265 122.0 pcf", "Moisture 8.2\u201311.2%", "Moisture dev. from wopt", "Result"],
        ["FD-14 (B-3)", "124.8", "6.1", "97.2%", "PASS", "FAIL", "\u22123.1%", "REJECT"],
        ["FD-15 (D-5)", "123.5", "9.8", "96.2%", "PASS", "PASS", "+0.6%", "ACCEPT"],
        ["FD-16 (F-4)", "122.9", "10.4", "95.7%", "PASS", "PASS", "+1.2%", "ACCEPT"],
        ["FD-17 (G-2)", "126.1", "5.8", "98.2%", "PASS", "FAIL", "\u22123.4%", "REJECT"],
    ], "col_widths": [0.85, 0.7, 0.6, 0.95, 0.8, 0.85, 0.9, 0.95], "font_pt": 8},
    {"t": "Finding 6 \u2013 Density-only evaluation is prohibited. SF-26-0708 evaluated only density: the results column is headed \u201cDensity Pass/Fail\u201d (pp.1\u20132), the \u201cSpecification Requirement\u201d (p.1, \u00a74) cites only \u201cminimum in-place dry density \u2026 not less than 95 percent of the maximum dry density determined by the reference Proctor,\u201d and the disposition (p.2, \u00a76) states the fill \u201cis accepted for density.\u201d Spec Art. 3.4.D expressly prohibits acceptance on density alone and requires both criteria independently; Art. 3.7.B requires the report to state the moisture deviation from optimum and an accept/reject disposition against Art. 3.4.B. Notably, against the report\u2019s own (wrong) D698 basis (wopt = 12.1%; window 11.1%\u201314.1%), all four measured moistures (5.8\u201310.4%) fall below the lower limit, so the moisture criterion fails at every location on either basis. The report\u2019s \u201cPASS\u201d is therefore wrong both as to the reference standard and as to the criterion evaluated."},
    {"t": "Finding 7 \u2013 Reporting non-conformities (Art. 3.7.B). The report (a) identifies D698, not the D1557 Method C, denominators; (b) does not report moisture deviation from optimum; and (c) states a density-only disposition rather than one against Art. 3.4.B. Each is a required report content under Art. 3.7.B."},
    {"t": "Finding 8 \u2013 Testing method, equipment, calibration, frequency and timing (substantially compliant). Testing was performed by Vantree, the Owner\u2019s independent laboratory (Art. 1.4.A), per ASTM D6938 direct-transmission at a 6-in probe depth with a Troxler Model 3440 gauge, annual factory calibration dated 02/06/2026, standard-count checked on site 07/08/2026 before the first test (SF-26-0708, p.1, \u00a72; Art. 1.4.B). Four tests were taken on Lift 6 over the 11,400 sf pad, satisfying Art. 3.7.A.1 (one per 5,000 sf \u2192 3, and \u22653 per lift). The report was issued within 24 hours of testing (tested 07/08, issued 07/09) (Art. 3.7.B). Lift-by-lift testing for Lifts 1\u20135 is recorded in the placement log as reports FDR-BA-01 to FDR-BA-05, three tests per lift (Art. 1.6.B); those reports are not part of this review and their Proctor basis must be confirmed (see Section 5)."},
    {"t": "Finding 9 \u2013 Placement and sequence context (substantially compliant). The placement log (RB-FPR-BA-2026) records: subgrade stripped to El. 745.0 and proof-rolled 06/18/2026 with a loaded tandem-axle dump truck in Vantree\u2019s presence, with written acceptance by Thelbridge (memo TPM-26-063, 06/18/2026) (Art. 3.2 / 1.6.A); a production test strip on 06/19/2026 establishing 6 coverage passes of the CS56B smooth-drum with pneumatic follow-pass at 8-in loose lifts (Art. 3.4.A); six 8-in loose lifts placed 06/22\u201307/08/2026 to finished grade El. 748.6; and an interim rework pass near Grid E-4 on 06/30 for dry-side moisture correction. Note 7 records high ambient temperatures and surface moisture loss between spreading and rolling on 06/26 and 06/30 \u2013 consistent with the dry moisture readings in SF-26-0708 and supportive of the moisture deficiency found in Finding 5."},
    {"t": "Finding 10 \u2013 Downstream dependency. The Contractor\u2019s Level-3 pour-readiness notification (07/14/2026) cites SF-26-0708 as supporting the 07/22/2026 Level-3 hold-point, asserting \u201call four tests exceed 95% requirement.\u201d That assertion is a density-only claim evaluated against the wrong (D698) reference. Release of the Level-3 hold-point cannot rest on SF-26-0708 as issued; the slab-on-grade subgrade is a prerequisite element beneath that work and is not accepted."},
    {"t": "Sufficiency of what was done and recorded. The testing itself (method, equipment, calibration, frequency, timing, laboratory independence) was substantially in accordance with Section 31 20 00. The reporting and the evaluation of results were not: the report used the wrong laboratory reference and evaluated density only, omitting the moisture criterion. What was done and recorded is therefore not sufficient to support an acceptance determination under Section 31 20 00 \u2013 the record supports rejection, not acceptance.", "bold": False},
]
fill_section(paras[16], paras[17], findings_blocks)

# ================= SECTION 5: CONCLUSION AND RECOMMENDATION =================
concl_blocks = [
    {"t": "DETERMINATION: REJECTED.", "bold": True},
    {"t": "The slab-on-grade fill compaction documented in Field Density Report SF-26-0708 does not meet the acceptance criteria of Specification Section 31 20 00, Article 3.4.B, and the report is not a sufficient basis for acceptance. The fill is NOT accepted as the slab-on-grade subgrade."},
    {"t": "Basis of rejection:", "bold": True},
    {"t": "1. The results were evaluated against the wrong laboratory reference \u2013 ASTM D698 Method A, Vantree Report VMT-2024-0403-P1B (a superseded 04/03/2024 Phase-1 Wexford Ridge clay-borrow characterization; CL-ML, 68% passing No. 200, PI = 11) \u2013 rather than the governing ASTM D1557 Method C reference for the placed Larchwood Pit structural fill (VMT-25-0918-P04; \u03b3d,max = 128.4 pcf, wopt = 9.2%), contrary to Arts. 1.2, 1.4.C, 2.1.D and 3.7.B."},
    {"t": "2. On the correct D1557 basis, two of four test locations fail the moisture criterion: FD-14 (Grid B-3, 6.1%) and FD-17 (Grid G-2, 5.8%) are below the 8.2% lower limit (Art. 3.4.B). The fill is under-conditioned on moisture at those locations."},
    {"t": "3. The report evaluated density only, contrary to Art. 3.4.D, and omitted the moisture deviation and the Art. 3.4.B disposition required by Art. 3.7.B. (On the report\u2019s own D698 basis, all four readings fail the moisture criterion as well.)"},
    {"t": "Action required \u2013 what must be in hand before anything is built on this fill. No capillary break course and no slab-on-grade construction may be placed on this fill until all of the following are complete and in hand:", "bold": True},
    {"t": "a. Rework of the failing locations. Scarify, moisture-condition to within 8.2%\u201311.2%, and recompact the areas represented by FD-14 (Grid B-3) and FD-17 (Grid G-2), then retest by Vantree; both the density criterion (\u2265122.0 pcf) and the moisture criterion (8.2%\u201311.2%) must be satisfied on the retest (Art. 3.4.C). Because all four Lift 6 readings were dry and the placement log records high-temperature surface moisture loss, the moisture window must be verified across the full Lift 6 footprint, not only at the two flagged locations; isolated failing tests may not be averaged (Art. 3.4.C.3)."},
    {"t": "b. A corrected field density report. Vantree to re-issue (or formally supplement) the report evaluated against the governing D1557 Method C denominators (VMT-25-0918-P04: 128.4 pcf / 9.2%), reporting for each location the measured dry density, measured moisture, percent compaction, moisture deviation from optimum, and an accept/reject disposition against Art. 3.4.B (Arts. 3.7.B and 3.4.D)."},
    {"t": "c. Confirmation of placed-material correspondence. Confirm that the stockpile north of Block C (approved for reuse per RFI 079) is the material characterized by VMT-25-0918-P04 (Art. 1.4.C, 2.1.D); if a material change has occurred, a new ASTM D1557 Method C determination is required before acceptance (Art. 3.7.A.2)."},
    {"t": "d. Confirmation of the earlier lifts. Submit and review the lift-by-lift field density reports for Lifts 1\u20135 (FDR-BA-01 to FDR-BA-05) to confirm they were evaluated against the D1557 basis and satisfy both criteria; any lift reported on the D698 basis requires the same re-evaluation and, if warranted, rework (Arts. 1.6.B and 3.7.C)."},
    {"t": "e. Protection. Once accepted, protect the fill from disturbance, precipitation softening, freezing, and construction traffic until the capillary break course and slab-on-grade are placed (Art. 3.8)."},
    {"t": "Register closure. This record closes Verification Register Item 054 with a determination of REJECTED. The verification question posed by the item \u2013 whether the field density results were evaluated against the appropriate laboratory reference compaction standard for this fill, and whether the compaction is accepted or rejected under Spec 31 20 00 Art. 3.4.B \u2013 is answered: the results were evaluated against the wrong (D698) standard, and the compaction is REJECTED on the governing D1557 basis. Item 054 is therefore closed as rejected within the 07/20/2026 verification window. The Level-3 pour hold-point (07/22/2026) cannot be released on the basis of SF-26-0708 as issued; acceptance of the fill \u2013 and release for construction on it \u2013 is contingent on completion of actions (a)\u2013(e) above and a re-submission that demonstrates compliance with Art. 3.4.B on the D1557 basis."},
]
fill_section(paras[19], paras[20], concl_blocks)

# ---- Signature block (paras 23..26) ----
# paras[23]='Name' label, [24]='Title', [25]=company line, [26]='Date'
def set_sig(p, label, value):
    clear_runs(p)
    rl = p.add_run(label + ": ")
    rl.font.name = BODY_FONT; rl.font.size = Pt(BODY_PT); rl.font.bold = True
    rv = p.add_run(value)
    rv.font.name = BODY_FONT; rv.font.size = Pt(BODY_PT)

set_sig(paras[23], "Name", "Karen Tarbray")
set_sig(paras[24], "Title", "Materials / QA Reviewer")
# paras[25] is the company line \u2013 leave as is (template)
set_sig(paras[26], "Date", "07/16/2026")

doc.save(OUT)
print("Saved:", OUT)
print("Paragraph count:", len(doc.paragraphs), "Tables:", len(doc.tables))
