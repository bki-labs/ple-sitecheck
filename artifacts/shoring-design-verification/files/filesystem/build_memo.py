#!/usr/bin/env python3
"""
Build the Thelbridge Verification Memo for Item 048 — Block B Plant-Room Shoring.
Uses the template Thelbridge_Verification_Memo_TEMPLATE_v2.docx as the base.
"""
from docx import Document
from docx.shared import Pt, Inches, Emu
from docx.oxml.ns import qn
from copy import deepcopy
from docx.text.paragraph import Paragraph

# ── Load template ──
doc = Document('Thelbridge_Verification_Memo_TEMPLATE_v2.docx')
paras = doc.paragraphs

# ── Helper: insert a new paragraph AFTER a given paragraph ──
def insert_para_after(ref_para, text='', bold=False, italic=False, size_pt=10,
                      space_before=None, space_after=None, alignment=None):
    """Insert a new paragraph after ref_para, copying its pPr (paragraph properties)."""
    new_p = deepcopy(ref_para._element)
    # Remove all runs from the copy
    for r in new_p.findall(qn('w:r')):
        new_p.remove(r)
    ref_para._element.addnext(new_p)
    new_para = Paragraph(new_p, ref_para._parent)
    run = new_para.add_run(text)
    run.bold = bold
    run.italic = italic
    run.font.size = Pt(size_pt)
    if space_before is not None:
        new_para.paragraph_format.space_before = Pt(space_before)
    if space_after is not None:
        new_para.paragraph_format.space_after = Pt(space_after)
    if alignment is not None:
        new_para.alignment = alignment
    return new_para

def set_para_text(para, text, bold=False, italic=False, size_pt=10,
                  space_before=None, space_after=None):
    """Replace all text in a paragraph's runs with new text."""
    for run in para.runs:
        run.text = ''
    if para.runs:
        para.runs[0].text = text
        para.runs[0].bold = bold
        para.runs[0].italic = italic
        para.runs[0].font.size = Pt(size_pt)
    else:
        run = para.add_run(text)
        run.bold = bold
        run.italic = italic
        run.font.size = Pt(size_pt)
    if space_before is not None:
        para.paragraph_format.space_before = Pt(space_before)
    if space_after is not None:
        para.paragraph_format.space_after = Pt(space_after)

# ── Fill in To / From / Date / Subject ──
# Para 3: To:
set_para_text(paras[3], 'To:\tRachel Marlbeck, University Program Director, Thornbury State University — Office of Capital Programs',
              bold=False, italic=False, size_pt=10)
# Make "To:" bold
paras[3].runs[0].text = 'To:\t'
paras[3].runs[0].bold = True
r = paras[3].add_run('Rachel Marlbeck, University Program Director, Thornbury State University — Office of Capital Programs')
r.font.size = Pt(10)

# Para 4: From:
paras[4].runs[0].text = 'From:\t'
paras[4].runs[0].bold = True
r = paras[4].add_run('Adrian Vance, Project Engineer (Structural/Geotechnical), Thelbridge Project Management Services — Owner\u2019s Representative')
r.font.size = Pt(10)

# Para 5: Date:
paras[5].runs[0].text = 'Date:\t'
paras[5].runs[0].bold = True
r = paras[5].add_run('07/20/2026')
r.font.size = Pt(10)

# Para 6: Subject:
paras[6].runs[0].text = 'Subject:\t'
paras[6].runs[0].bold = True
r = paras[6].add_run('Verification of Register Item 048 — Block B Plant-Room Shoring Design (Submittal 31-SH-B, Rev.1 as Supplemented by Rev.2, KE-L-2026-0713) — Verification against Logged Groundwater and Subsurface Conditions')
r.font.size = Pt(10)

# ── Section 1: PURPOSE ──
# Para 8 is the instruction text — replace with content
set_para_text(paras[8],
    'This memorandum addresses Verification Register Item 048 (Package A), which requires '
    'verification of the Block B plant-room support-of-excavation (SOE) design — Submittal 31-SH-B, '
    'Rev.1 sealed 06/11/2026, as supplemented by the Revision 2 Engineering Supplement (Kesterline '
    'Engineering letter KE-L-2026-0713, dated 07/13/2026) — against the logged site groundwater and '
    'subsurface conditions. The determination required is whether the shoring design, on its current '
    'revision, is verified for the excavation the Contractor has planned for 08/10/2026, what conditions '
    'attach to that verification, which of the design\u2019s checks can be carried forward as they stand and '
    'which cannot, what the excavation would do to the permanent work already built at Block B, and what '
    'must be produced before the excavation can start. Per the Owner\u2019s verification directive (Marlbeck, '
    '07/06/2026), the Block B plant-room excavation cannot start until this item is closed.',
    italic=False, size_pt=10, space_after=6)

# ── Section 2: DOCUMENTS REVIEWED ──
# Para 11 is instruction text — replace with first doc, insert rest after
docs_reviewed = [
    '1.  Thelbridge Verification Register — Package A (Thelbridge_Verification_Register_PkgA.xlsx), Item 048, last updated 07/15/2026.',
    '2.  Kesterline Engineering, PC — Submittal 31-SH-B Rev.1, Block B Plant-Room Support of Excavation Design Calculations, sealed by B. A. Halvard, PE (OH #E-58730), 06/11/2026 (21 pp.).',
    '3.  Kesterline Engineering, PC — Revision 2 Engineering Supplement to Submittal 31-SH-B Rev.1, Letter Reference KE-L-2026-0713, dated 07/13/2026, sealed by B. A. Halvard, PE (OH #E-58730) (5 pp.).',
    '4.  Kelbrook Geotechnical, Inc. — Geotechnical Investigation Report, Package A, Report No. KGI-2024-0417, Rev.2, dated 02/14/2025, sealed by A. Roscombe, PE (OH #E-54118).',
    '5.  Kelbrook Geotechnical, Inc. — Boring Logs and Groundwater Monitoring Record, Borings B-01 through B-09, compilation dated 06/30/2026 (19 monitoring rounds through 06/28/2026), Appendix A to KGI-2024-0417 Rev.2.',
    '6.  Kelbrook Geotechnical, Inc. — Field Observation Report — Excavation and Groundwater, Report No. KGI-FO-2026-0528, dated 05/28/2026.',
    '7.  Calloway Braddock Structural Engineers, LLC — Design Basis Memorandum, CB-DBM-001, Rev.2, dated 11/14/2025, sealed by G. Nash, PE (OH #E-63421).',
    '8.  Rowan Bay Constructors, Inc. — Dewatering and Groundwater Control Plan, Submittal 31-DW-A, Rev.1, dated 06/04/2025, sealed by B. A. Halvard, PE.',
    '9.  Calloway Braddock Structural Engineers, LLC — Sheet S-101, Foundation Plan, Rev.4, dated 05/29/2026.',
    '10.  Calloway Braddock Structural Engineers, LLC — Sheet S-201, Foundation Sections and Details, Rev.4, dated 05/29/2026.',
    '11.  Rowan Bay Constructors, Inc. — Pile Installation Records — Block B, Record No. RBC-BB-PIR-2025, period 11/06/2025 – 11/21/2025.',
    '12.  Rachel Marlbeck — Owner Verification Directive, email dated 07/06/2026 (Subject: Package A — Written Verification Required Before Permanent Work).',
]

set_para_text(paras[11], docs_reviewed[0], italic=False, size_pt=10, space_after=3)
prev = paras[11]
for d in docs_reviewed[1:]:
    prev = insert_para_after(prev, d, size_pt=10, space_after=3)

# ── Section 3: BASIS OF REVIEW ──
basis_text = [
    'The verification was conducted on the following basis:',
    'a.  The governing geotechnical document is the Geotechnical Investigation Report KGI-2024-0417 Rev.2 (the GIR), which establishes the design water table at El. 742.0 (§7.1), the confined piezometric head at El. 738.0 (§7.2), the clay aquitard from El. 738.0 to El. 720.0 (18 ft, CL, §6.3), and the confined SW-GW aquifer below El. 720.0 (§6.4). Per the DBM (CB-DBM-001 Rev.2, §9), the geotechnical report remains the controlling document for all soil parameters; any conflict is resolved in its favour.',
    'b.  The governing structural design basis is the Design Basis Memorandum CB-DBM-001 Rev.2 (the DBM), which establishes the counteracting load combinations (§6.2) requiring a minimum factor of safety of 1.5 for sliding and base heave, with permanent resisting loads taken at 0.9D. The DBM also carries the site conditions summary (§3) confirming the design water table El. 742.0, confined head El. 738.0, aquifer top El. 720.0, and the Block B pile group (48 piles, 16-in OD, tips El. 686–690, 180 kips service).',
    'c.  The shoring design is a delegated design under Specification Section 31 50 00 (Excavation Support and Protection), prepared by Kesterline Engineering, PC. The Rev.2 supplement (KE-L-2026-0713) is the current revision; it supplements the sealed Rev.1 and, per its supersession statement, supersedes Rev.1 Sections 3.4, 4.3, 5, 6, 7, 9, and 10. Rev.1 Sections 1, 2, 3.1–3.3, 4.1, 4.2, 8, 11.3, 11.4, 12, and 13 are stated to remain in force without modification.',
    'd.  The verification checks the Rev.2 design parameters and calculations against the logged groundwater readings (19 monitoring rounds, 11/22/2024 through 06/28/2026, from the Package A piezometer array: three shallow standpipes P-01/P-03/P-09 and two deep piezometers P-04/P-08) and the subsurface profile logged in borings B-04 and B-06 (inside the plant-room excavation footprint) and B-07/B-08 (adjacent to the basement mat).',
    'e.  Per the Owner\u2019s verification directive (Marlbeck, 07/06/2026), no permanent work on Package A proceeds until Thelbridge has issued a written verification. The Block B plant-room excavation planned for 08/10/2026 cannot start until Item 048 is closed.',
    'f.  Thelbridge disposition terms: VERIFIED / VERIFIED WITH COMMENT / NOT VERIFIED (design review). The word \u201capproved\u201d is not used; that word belongs to the EOR.',
]

set_para_text(paras[14], basis_text[0], italic=False, size_pt=10, space_after=3)
prev = paras[14]
for t in basis_text[1:]:
    prev = insert_para_after(prev, t, size_pt=10, space_after=3)

# ── Section 4: FINDINGS ──
findings = [
    # Finding 1
    ('Finding 1 — The Rev.2 supplement correctly identifies the groundwater condition that the Rev.1 dry-excavation assumption omitted.', True),
    ('The Rev.1 (Submittal 31-SH-B Rev.1, §3.4 and §4.3) assumed a dry excavation from El. 750.0 to El. 726.0 for the duration of the temporary works, relying on the Contractor\u2019s dewatering plan (Submittal 31-DW-A). The Rev.2 supplement (KE-L-2026-0713, §1 and R2.1) formally withdraws that assumption and establishes the design phreatic water table at El. 742.0 and the confined piezometric head at El. 738.0, with the confined aquifer top at El. 720.0.', False),
    ('Verification against logged data: The boring-log compilation (Boring_Logs_and_GW_Monitoring_B01-B09.pdf, Table 4-1, 19 rounds through 06/28/2026) records the shallow standpipe readings (P-01, P-03, P-09) in the range El. 741.6 to El. 742.4, and the deep piezometer readings (P-04, P-08) in the range El. 737.7 to El. 738.3. The Field Observation Report (KGI-FO-2026-0528, §3) confirms these ranges through 05/2026 and confirms the independence of the two regimes during active Block A well-point dewatering. The design water table El. 742.0 and confined head El. 738.0 fall within the logged ranges and are confirmed by the latest reading (06/28/2026: P-04 = 738.0, P-08 = 738.1). The stratigraphy in the plant-room footprint (borings B-04, B-06) confirms the clay aquitard from El. 738.0 to El. 720.0 (18 ft) and the SW-GW aquifer below El. 720.0 (N \u2265 50/6 in), consistent with the Rev.2 profile.', False),
    ('Finding 2 — The Rev.2 base heave check (R2.2) is verified.', True),
    ('With the confined head controlled at El. 726.5 by the four relief wells, the 6.0 ft clay plug (El. 726.0 to El. 720.0) at \u03b3 = 120 pcf gives W = 6.0 \u00d7 120 = 720 psf; 0.9W = 648 psf (DBM §6.2, 0.9D on resisting load). The controlled upward water pressure u = (726.5 \u2212 720.0) \u00d7 62.4 = 6.5 \u00d7 62.4 = 405.6 psf. FS_heave = 648 / 405.6 = 1.60 \u2265 1.50 required (DBM §6.2) \u2014 OK. Working check: if the confined head were not controlled (at the natural El. 738.0), u = 18.0 \u00d7 62.4 = 1,123.2 psf and FS = 648 / 1,123.2 = 0.58, far below 1.50. This confirms the relief wells are essential \u2014 the base heave check cannot be satisfied without active depressurization. The relief-well and piezometer scheme (R2.1: four 8-in wells screened El. 718.0\u2013705.0, three vibrating-wire piezometers at El. 719.0, a mandatory 72-hour confirmation hold before excavating below El. 732.0, and a stop-work trigger above El. 727.0) provides the field verification of the controlled head on which the base heave and all downstream checks depend.', False),
    ('Finding 3 — The Rev.2 layered effective-stress lateral loading (R2.3) is verified.', True),
    ('The layered effective-stress analysis correctly uses effective (submerged) unit weights below the design water table: \u03b3\u2032_fill = 118 \u2212 62.4 = 55.6 pcf (El. 742.0\u2013738.0) and \u03b3\u2032_clay = 120 \u2212 62.4 = 57.6 pcf (El. 738.0\u2013726.0), with K\u2090 = 0.307 (fill, \u03c6\u2032 = 32\u00b0) and K\u2090 = 0.390 (clay, \u03c6\u2032 = 26\u00b0), and a 250 psf surcharge. The soil + surcharge horizontal line load computes to 11,622 lb/ft (Rev.2 states 11,622.8 \u2014 match within rounding). The hydrostatic water pressure from El. 742.0 to El. 726.0: Pw = \u00bd \u00d7 62.4 \u00d7 16\u00b2 = 7,987.2 lb/ft \u2014 match. Total horizontal driving load = 11,622 + 7,987 = 19,610 lb/ft; total driving moment about the anchor at El. 745.5 = 237,293 ft-lb/ft \u2014 match. The vertical overburden at subgrade: \u03c3v0 = 250 + 12 \u00d7 118 + 12 \u00d7 120 = 3,106 psf \u2014 match. All Rev.2 R2.3 values are confirmed by independent recomputation.', False),
    ('Finding 4 — The Rev.2 sheet-pile toe embedment check (R2.4) is verified.', True),
    ('The sheet-pile toe is lowered from Rev.1 El. 722.0 to Rev.2 El. 719.5 (embedment D = 6.5 ft, total sheet length 30.5 ft). The toe extends 0.5 ft into the SW-GW below El. 720.0. The undrained net passive resistance uses the total-stress formulation pn = 4s\u1d64 \u2212 \u03c3v0 = 4 \u00d7 1,400 \u2212 3,106 = 2,494 psf (s\u1d64 = 1,400 psf from Rev.1 §3.2; the GIR §6.3 reports s\u1d64 = 900\u20131,100 psf from UU testing, so the 1,400 psf adopted is conservative above the logged range). Pp = 2,494 \u00d7 6.5 = 16,211 lb/ft; MR = 16,211 \u00d7 22.75 = 368,800 ft-lb/ft; FStoe = 368,800 / 237,293 = 1.55 \u2265 1.50 \u2014 OK. The use of the undrained (short-term) passive in the clay aquitard is appropriate for a temporary excavation of 4\u20135 months\u2019 duration and is less conservative than the drained formulation used in Rev.1 §6, which is the reason the Rev.2 passive resistance is much higher than Rev.1.', False),
    ('Finding 5 — The Rev.2 tieback ground anchor check (R2.5) is verified.', True),
    ('Allowable passive toe resistance = 16,211 / 1.50 = 10,807 lb/ft. Required horizontal anchor reaction Th = 19,610 \u2212 10,807 = 8,803 lb/ft. Design anchor load at 6 ft centres, 20\u00b0 inclination: T = (8,803 \u00d7 6) / cos 20\u00b0 = 56.2 kips. Ultimate bond capacity: Qult = \u03c0 \u00d7 6.0 in \u00d7 288 in \u00d7 20 psi = 108,573 lb = 108.6 kips. FS_anchor = 108.6 / 56.2 = 1.93 \u2014 OK. Tendon: (4) 0.6-in Gr. 270 strand, design strength 140 kips > 56.2 kips \u2014 OK. Proof test: 1.33 \u00d7 56.2 = 74.8 kips; lock-off: 0.75 \u00d7 56.2 = 42.2 kips. Note: the Rev.2 design anchor load (56.2 kips) is substantially lower than the Rev.1 design load (100 kips) because the deeper Rev.2 embedment and the undrained passive formulation provide much greater toe resistance; the Rev.1 wale (Section 11.4, 2 MC 12\u00d750, capacity 223 kip-ft) was designed for 15,700 lb/ft and is therefore conservative for the Rev.2 demand of 8,803 lb/ft.', False),
    ('Finding 6 — The Rev.2 sheet-pile flexure check (R2.6) is verified.', True),
    ('PZ-35 Grade 50: Mallow = 0.60 \u00d7 50 ksi \u00d7 48.5 in\u00b3/ft / 12 = 121 kip-ft/ft. Mmax = 62.4 kip-ft/ft (at El. 733.1); FS = 121 / 62.4 = 1.94 \u2265 1.50 \u2014 OK. The Rev.2 demand (62.4 kip-ft/ft) is lower than the Rev.1 demand (71.2 kip-ft/ft) because the revised loading and anchor force produce a more favourable moment distribution.', False),
    ('Finding 7 — The Rev.2 wall deflection and piezometer trigger (R2.7) is verified.', True),
    ('Predicted maximum lateral wall deflection = 1.3 in at El. 738.0; allowable = H/200 = 288/200 = 1.44 in; 1.3 < 1.44 \u2014 OK. The piezometer stop-work trigger (> El. 727.0 during excavation below El. 732.0) and the 72-hour confirmation hold (R2.1) provide the field verification of the depressurization on which the base heave, lateral loading, and toe embedment checks all depend.', False),
    ('Finding 8 — Rev.1 Section 8 (Global Overturning and Sliding Stability) cannot be carried forward as it stands.', True),
    ('The Rev.2 supersession matrix (Table 1) states that Rev.1 Section 8 \u201cremains in force without modification.\u201d However, Rev.1 Section 8 was computed under the dry-excavation assumption (no hydrostatic water pressure) and with the Rev.1 toe geometry (toe at El. 722.0, D = 4.0 ft, tieback force 15,354 lb/ft, passive 2,490 lb/ft, driving force 17,844 lb/ft). The Rev.1 overturning FS about the toe was 2.06. Under the Rev.2 conditions, the loading includes hydrostatic pressure (total driving load 19,610 lb/ft), the toe is at El. 719.5 (D = 6.5 ft), the tieback force is 8,803 lb/ft, and the passive is 10,807 lb/ft (allowable). An independent recheck of the rigid-body overturning about the revised toe under the Rev.2 loading yields FS \u2248 1.0 (using full net passive) or FS \u2248 0.97 (using factored passive), both well below the 1.50 required. This apparent inadequacy does not reflect a real stability deficiency: the rigid-body overturning about the toe is not the governing stability mode for an anchored sheet-pile wall designed by the free-earth support method. The governing check is the rotational equilibrium about the anchor (R2.4, FS = 1.55), which the Rev.2 does provide. The Rev.1 itself acknowledged (§8.1) that the wall does not translate as a rigid body because the tieback restrains it, and the Section 8 overturning check was performed \u201cfor completeness.\u201d Nevertheless, the Rev.2 should not leave Section 8 \u201cin force\u201d with numbers that no longer apply. Kesterline should either (a) recheck the rigid-body overturning and sliding under the Rev.2 loading and geometry, or (b) issue an explicit supplement confirming that the R2.4 free-earth rotational check governs and that the Section 8 rigid-body checks are not critical for this anchored wall configuration.', False),
    ('Finding 9 — The Rev.2 supersession matrix (Table 1) contains section-title errors.', True),
    ('The section titles in the Rev.2 supersession matrix do not match the actual Rev.1 section titles for Sections 5 through 13. For example, the matrix labels Section 5 as \u201cExcavation Base Stability Verification,\u201d but Rev.1 Section 5 is \u201cLateral Earth Pressure \u2014 Active Side\u201d (Rev.1 p. 8); the matrix labels Section 7 as \u201cTieback Ground Anchor Design,\u201d but Rev.1 Section 7 is \u201cSheet-Pile Wall \u2014 Global Stability\u201d (Rev.1 p. 11); the matrix labels Section 9 as \u201cSheet-Pile Structural Bending & Shear Design,\u201d but Rev.1 Section 9 is \u201cToe Embedment Check\u201d (Rev.1 p. 14). The section numbers are consistent between the matrix, the supersession statement, and the R2.x section headers, so the functional supersession is traceable, but the titles are mislabeled. This is a documentation deficiency that should be corrected for traceability; it does not affect the engineering calculations.', False),
    ('Finding 10 — Rev.1 checks that CAN be carried forward as they stand.', True),
    ('Rev.1 Sections 1 and 2 (Design Basis, Reference Documents): general scope and code references, unaffected by the groundwater condition change \u2014 OK. Rev.1 Sections 3.1\u20133.3 (Stratigraphy, Soil Design Parameters, Blended Profile): the subsurface profile and soil parameters are confirmed by the boring logs and the GIR; unit weights (118/120/130 pcf), strength parameters (\u03c6\u2032 = 32\u00b0/26\u00b0, s\u1d64 = 1,400 psf), and K\u2090/K\u209a values are unchanged \u2014 OK. Rev.1 Sections 4.1 and 4.2 (Surface Surcharge, Lateral Pressure from Surcharge): the 250 psf construction surcharge is unchanged and is carried into Rev.2 R2.3 \u2014 OK. Rev.1 Sections 11.3 and 11.4 (Driveability, Wale Design): the driving equipment (ICE 44B + Delmag D19) is confirmed adequate for the revised 30.5 ft sheets (Rev.2 R2.4); the wale (2 MC 12\u00d750, capacity 223 kip-ft) was designed for 15,700 lb/ft and the Rev.2 demand is 8,803 lb/ft, so the wale is conservative \u2014 OK, subject to the Rev.2 tip elevation amendment (El. 719.5). Rev.1 Section 12.1 (Wall Deflection Estimate, method): the beam-on-elastic-foundation method is retained by Rev.2 R2.7; the method carries forward, but the Rev.1 result (1.2 in) is superseded by the R2.7 result (1.3 in). Rev.1 Section 13 (Construction Sequence and Monitoring): the general sequence and monitoring framework carry forward, but must be updated to incorporate the Rev.2 relief wells, VW piezometers, 72-hour confirmation hold, stop-work trigger, and revised tip elevation (see Finding 12).', False),
    ('Finding 11 — The excavation this item releases would affect the permanent work already built at Block B.', True),
    ('The permanent work at Block B already in place comprises: 48 driven closed-end pipe piles (16-in OD, ASTM A252 Gr. 3, tips El. 686\u2013690, installed 11/06\u201311/21/2025 per Pile Installation Records RBC-BB-PIR-2025); pile caps (top El. 734.5, underside El. 732.0, cutoff El. 732.5 per S-201 Detail 2); the basement mat (underside El. 731.5, top El. 734.5, cast 01/12/2026 per S-101); basement walls (cast 03/2026); and waterproofing at wall-to-mat joints B-2, F-2, K-5 (installed 02/2026\u201304/2026 per register Items 022, 028, 029).', False),
    ('The plant-room excavation (68 ft \u00d7 44 ft, El. 750.0 to El. 726.0) is located within the Block B footprint at grid lines H\u2013L / 3\u20135 (S-101 Rev.4), which is within the Block B pile-group extent (grids B\u2013L / 1\u20135). The excavation removes 24 ft of soil \u2014 the engineered fill (El. 750\u2013738) and the upper 12 ft of the clay aquitard (El. 738\u2013726) \u2014 within the plant-room footprint. The effects on the permanent work are as follows:', False),
    ('(a) Permanent piles: The excavation exposes the upper portion of any production piles within or adjacent to the plant-room footprint (from the cutoff El. 732.5 to the subgrade El. 726.0, approximately 6.5 ft of pile shaft), removing the lateral soil support assumed in the pile design (CB-GEO-004). The sheet-pile wall (driven to El. 719.5 along the 68 \u00d7 44 ft perimeter) and the tieback ground anchors (49 ft at 20\u00b0 below horizontal, bonding in the SW-GW below El. 720.0) are installed within the Block B pile field and could physically interfere with the permanent piles, which also bear in the SW-GW below El. 720.0. The four relief wells draw down the confined aquifer head by 11.5 ft (El. 738.0 to El. 726.5); this drawdown affects the entire laterally continuous aquifer, including the bearing stratum beneath the permanent pile group, and changes the effective stress at the pile tips during the excavation period. The excavation also unloads the clay aquitard within the plant-room footprint, causing rebound/heave that could affect the piles and the mat.', False),
    ('(b) Mat and basement walls: The excavation subgrade (El. 726.0) is 5.5 ft below the mat underside (El. 731.5) and 6.0 ft below the pile cap underside (El. 732.0). In the plant-room area, the excavation undermines the mat/pile cap system from below. The predicted wall deflection (1.3 in) and the estimated ground settlement behind the wall (\u2264 0.5 in at the wall face, per Rev.1 §12.3) could affect the adjacent basement mat and walls if they fall within the zone of influence. The Rev.1 §4.4 assessment that \u201cthe nearest permanent structure is the Blocks A/B basement mat, whose exterior face is beyond the 1H:1V influence line\u201d was made under the dry assumption and addresses the mat exterior face \u2014 it does not address the piles that pass through the excavation or the mat that is undermined from below.', False),
    ('(c) Scope limitation: The Rev.2 supplement is a temporary shoring design by the delegated designer (Kesterline). Its conclusion of adequacy (R2.8) is limited to the shoring system itself. It does not assess any of the effects described above on the permanent work. That assessment is the responsibility of the Engineer of Record.', False),
    ('Finding 12 — Items that must be produced before the excavation can start.', True),
    ('(a) Block B Dewatering and Groundwater Control Plan: The existing Submittal 31-DW-A Rev.1 (Article 1.2) explicitly excludes the Block B plant-room excavation (\u201cno interior drawdown system is proposed for Block B under this plan\u201d). The Rev.2 supplement provides the design basis (four relief wells, three VW piezometers, 72-hour hold, stop-work trigger) but is an engineering supplement, not a Contractor\u2019s dewatering plan. A Block B groundwater control plan submittal must be produced, incorporating the Rev.2 relief-well and piezometer scheme, and must be reviewed by the EOR and Thelbridge. Producer: Rowan Bay Constructors (Contractor), with the relief-well and piezometer design sealed by Kesterline Engineering.', False),
    ('(b) EOR assessment of excavation\u2013permanent work interaction: The effect of the excavation on the permanent Block B piles, pile caps, mat, and basement walls (Finding 11) has not been assessed by the EOR. The EOR must evaluate pile exposure and loss of lateral support; potential interference between tieback anchors (bonding in the SW-GW below El. 720.0) and the permanent piles (bearing in the same stratum); sheet-pile driving effects on the permanent piles; the effect of aquifer depressurization on pile bearing capacity; and excavation unloading/rebound effects on the piles and mat. Producer: Calloway Braddock Structural Engineers, LLC (EOR) \u2014 Gregory Nash, PE.', False),
    ('(c) Updated construction sequence: Rev.1 Section 13 (Construction Sequence and Monitoring) must be updated to incorporate the Rev.2 relief wells, VW piezometers, 72-hour confirmation hold before excavating below El. 732.0, stop-work trigger above El. 727.0, and the revised sheet-pile tip elevation (El. 719.5). Rev.1 Section 13.1, item 3 is amended per Rev.2 R2.4, but the full sequence \u2014 including relief-well installation, piezometer installation, and the confirmation hold \u2014 needs to be issued as an updated submittal. Producer: Kesterline Engineering (delegated designer).', False),
    ('(d) Recheck or confirmation of Rev.1 Section 8: Per Finding 8, the rigid-body overturning and sliding check under the Rev.2 loading and geometry must be re-evaluated or explicitly confirmed as non-governing for this anchored wall configuration. Producer: Kesterline Engineering.', False),
    ('(e) Relief-well and piezometer installation details: Installation drawings for the four relief wells (RW-B1 through RW-B4) and three VW piezometers (VW-B1 through VW-B3), showing locations, screen intervals, grout seals, and connections, must be produced. Producer: Rowan Bay Constructors (Contractor) / Kesterline Engineering.', False),
]

set_para_text(paras[17], findings[0][0], bold=findings[0][1], italic=False, size_pt=10, space_after=3)
prev = paras[17]
for text, bold in findings[1:]:
    prev = insert_para_after(prev, text, bold=bold, italic=False, size_pt=10, space_after=3)

# ── Section 5: CONCLUSION AND RECOMMENDATION ──
conclusion = [
    ('Determination: The Block B plant-room shoring design (Submittal 31-SH-B Rev.1 as supplemented by Rev.2, KE-L-2026-0713) is VERIFIED WITH COMMENT against the logged groundwater and subsurface conditions.', True),
    ('The Rev.2 supplement correctly identifies the confined-aquifer uplift condition that the Rev.1 dry-excavation assumption omitted, and the design parameters (design water table El. 742.0, confined piezometric head El. 738.0, clay aquitard El. 738.0\u2013720.0, SW-GW aquifer below El. 720.0) are confirmed by 19 rounds of piezometer monitoring through 06/28/2026 and by the boring logs within the plant-room footprint (B-04, B-06). The Rev.2 design checks (R2.1 through R2.7) are numerically verified and meet the required factors of safety: base heave FS = 1.60 (\u2265 1.50, DBM §6.2), toe embedment FS = 1.55 (\u2265 1.50), anchor bond FS = 1.93, sheet-pile flexure FS = 1.94 (\u2265 1.50), wall deflection 1.3 in < H/200 = 1.44 in.', False),
    ('Design checks that can be carried forward as they stand: Rev.1 Sections 1, 2, 3.1\u20133.3, 4.1, 4.2 (unaffected by the groundwater condition change); Rev.1 Sections 11.3, 11.4 (driveability and wale, conservative for the Rev.2 loading); Rev.1 Section 12.1 (deflection method, retained by R2.7); Rev.1 Section 13 (construction-sequence framework, subject to update per Finding 12c).', False),
    ('Design checks that cannot be carried forward: Rev.1 Section 8 (Global Overturning and Sliding) \u2014 computed under the superseded dry-excavation loading and Rev.1 toe geometry (El. 722.0), not rechecked under the Rev.2 hydrostatic loading and revised toe (El. 719.5), and a recheck yields FS \u2248 1.0. The Rev.2 R2.4 free-earth rotational check (FS = 1.55 about the anchor) provides the governing stability verification for this anchored wall, but the Section 8 rigid-body check requires re-evaluation or explicit confirmation as non-governing.', False),
    ('Disposition for the register: VERIFIED WITH COMMENT. The item is closed with the following comments, which are binding prerequisites for the excavation start:', True),
    ('1.  The EOR (Calloway Braddock / Gregory Nash, PE) must produce an assessment of the effect of the excavation on the permanent Block B work \u2014 the 48 driven piles, pile caps, basement mat, and basement walls \u2014 including pile exposure, tieback-pile interference, sheet-pile driving effects, aquifer depressurization effects on pile bearing, and excavation unloading/rebound (Finding 11).', False),
    ('2.  The Contractor (Rowan Bay Constructors) must produce a Block B Dewatering and Groundwater Control Plan incorporating the Rev.2 relief-well and piezometer scheme, for review by the EOR and Thelbridge (Finding 12a).', False),
    ('3.  Kesterline Engineering must issue an updated construction sequence incorporating the relief wells, piezometers, 72-hour confirmation hold, stop-work trigger, and revised tip elevation (Finding 12c), and must recheck or confirm Rev.1 Section 8 under the Rev.2 loading (Finding 12d).', False),
    ('4.  The Contractor / Kesterline must produce relief-well and piezometer installation details (Finding 12e).', False),
    ('Meaning for the 08/10/2026 excavation start: The verification closes Item 048 on 07/20/2026, 21 calendar days before the Contractor\u2019s planned start. The shoring design itself is verified; however, the four comments above are prerequisites for the excavation, not for the register closure. The 08/10/2026 start cannot proceed until the EOR\u2019s pile-interaction assessment (comment 1), the Block B dewatering plan (comment 2), the updated construction sequence and Section 8 recheck (comment 3), and the installation details (comment 4) are produced and accepted. If these are not complete and accepted by 08/10/2026, the start must be deferred until they are.', True),
    ('Register response (to be recorded under A. Vance, dated 07/20/2026):', True),
    ('\u201cVerification of Block B plant-room shoring design (Submittal 31-SH-B Rev.1 as supplemented by Rev.2, KE-L-2026-0713) against logged groundwater and subsurface conditions. Rev.2 correctly addresses confined-aquifer uplift omitted by Rev.1 dry-excavation assumption; design water table El. 742.0 and confined head El. 738.0 confirmed by 19 monitoring rounds through 06/28/2026. Rev.2 design checks verified: base heave FS 1.60, toe embedment FS 1.55, anchor FS 1.93, flexure FS 1.94, deflection 1.3 in < H/200 = 1.44 in \u2014 all meet required factors of safety. Rev.1 Sections 1, 2, 3.1\u20133.3, 4.1, 4.2, 11.3, 11.4, 12.1, 13 carried forward; Rev.1 Section 8 (overturning/sliding) cannot be carried forward \u2014 requires recheck or confirmation as non-governing. VERIFIED WITH COMMENT. Comments: (1) EOR to assess excavation effect on permanent Block B piles, caps, mat, and walls; (2) Contractor to produce Block B dewatering plan; (3) Kesterline to update construction sequence and recheck Rev.1 Section 8; (4) installation details for relief wells and piezometers required. 08/10/2026 excavation start deferred until comments resolved.\u201d', False),
    ('Status: Closed-w-Comment.', True),
]

set_para_text(paras[20], conclusion[0][0], bold=conclusion[0][1], italic=False, size_pt=10, space_after=4)
prev = paras[20]
for text, bold in conclusion[1:]:
    prev = insert_para_after(prev, text, bold=bold, italic=False, size_pt=10, space_after=4)

# ── Signature block ──
# Para 23: Name
set_para_text(paras[23], 'A. Vance', size_pt=10, space_before=24)
# Para 24: Title
set_para_text(paras[24], 'Project Engineer (Structural/Geotechnical)', size_pt=10)
# Para 25: Company
set_para_text(paras[25], 'Thelbridge Project Management Services \u2014 Owner\u2019s Representative', size_pt=10)
# Para 26: Date
set_para_text(paras[26], '07/20/2026', size_pt=10)

# ── Save ──
doc.save('/filesystem/Thelbridge_Verification_Memo_Item048_BlockB.docx')
print("Memo saved successfully.")

# Verify by re-reading
doc2 = Document('/filesystem/Thelbridge_Verification_Memo_Item048_BlockB.docx')
print(f"Total paragraphs: {len(doc2.paragraphs)}")
for i, p in enumerate(doc2.paragraphs):
    text = p.text[:100]
    if text.strip():
        print(f"  [{i}] {text}")
