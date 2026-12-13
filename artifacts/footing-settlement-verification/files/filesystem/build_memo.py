#!/usr/bin/env python3
"""Build the Verification Memo for Item 051 — Block C Spread Footings."""

from docx import Document
from docx.shared import Pt, Inches, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH
from copy import deepcopy
from lxml import etree
import re

# ── Load the template to preserve styles, margins, default font ──
doc = Document('Thelbridge_Verification_Memo_TEMPLATE_v1.docx')

# Helper: font size constants (EMU as found in the template)
SZ_COMPANY = Pt(12)   # 152400
SZ_ADDR    = Pt(8)    # 101600
SZ_MEMO    = Pt(11)   # 139700
SZ_FIELD   = Pt(10)   # 127000
SZ_HEADING = Pt(10.5) # 133350
SZ_INSTR   = Pt(9)    # 114300
SZ_BODY    = Pt(10)   # 127000

FONT = 'Calibri'

def set_run(run, text, size, bold=None, italic=None):
    run.text = text
    run.font.name = FONT
    run.font.size = size
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic

def add_para_after(ref_para, text='', size=SZ_BODY, bold=None, italic=None, space_after=None):
    """Insert a new paragraph immediately after ref_para and return it."""
    new_p = etree.SubElement(ref_para._p.getparent(), ref_para._p.tag)
    ref_para._p.addnext(new_p)
    # Wrap in a python-docx Paragraph
    from docx.text.paragraph import Paragraph
    para = Paragraph(new_p, ref_para._parent)
    if text:
        r = para.add_run(text)
        r.font.name = FONT
        r.font.size = size
        if bold is not None:
            r.bold = bold
        if italic is not None:
            r.italic = italic
    if space_after is not None:
        pf = para.paragraph_format
        pf.space_after = space_after
    return para

# ── Clear the template body (we'll rebuild it) ──
# Remove all existing paragraphs
body = doc.element.body
for child in list(body):
    if child.tag.endswith('}p'):
        body.remove(child)

# ── Rebuild the document from scratch ──

def add_paragraph(text='', size=SZ_BODY, bold=None, italic=None, space_after=None, space_before=None):
    p = doc.add_paragraph()
    if text:
        r = p.add_run(text)
        r.font.name = FONT
        r.font.size = size
        if bold is not None:
            r.bold = bold
        if italic is not None:
            r.italic = italic
    pf = p.paragraph_format
    if space_after is not None:
        pf.space_after = space_after
    if space_before is not None:
        pf.space_before = space_before
    return p

def add_multi_run(runs, space_after=None):
    """Add a paragraph with multiple runs (list of (text, size, bold, italic) tuples)."""
    p = doc.add_paragraph()
    for text, size, bold, italic in runs:
        r = p.add_run(text)
        r.font.name = FONT
        r.font.size = size
        if bold is not None:
            r.bold = bold
        if italic is not None:
            r.italic = italic
    if space_after is not None:
        p.paragraph_format.space_after = space_after
    return p

# ═══════════════════════════════════════════════════
# HEADER
# ═══════════════════════════════════════════════════
add_paragraph('THELBRIDGE PROJECT MANAGEMENT SERVICES', SZ_COMPANY, bold=True, space_after=Pt(2))
add_paragraph('500 South High Street, Suite 720, Columbus, OH 43215  |  (614) 555-0125  |  thelbridgepm.com', SZ_ADDR, space_after=Pt(6))
add_paragraph('VERIFICATION MEMORANDUM', SZ_MEMO, bold=True, space_after=Pt(8))

# To / From / Date / Subject / Cc
add_multi_run([('To:\t', SZ_FIELD, True, None), ('Adrian Vance, Project Engineer', SZ_FIELD, None, None)], space_after=Pt(2))
add_multi_run([('From:\t', SZ_FIELD, True, None), ('Rahul Nimkar, Geotechnical Reviewer', SZ_FIELD, None, None)], space_after=Pt(2))
add_multi_run([('Date:\t', SZ_FIELD, True, None), ('07/20/2026', SZ_FIELD, None, None)], space_after=Pt(2))
add_multi_run([('Subject:\t', SZ_FIELD, True, None),
    ('Verification Register Item 051 — Block C Spread Footings, Long-Term Settlement of the Underlying CL Clay',
     SZ_FIELD, None, None)], space_after=Pt(2))
add_multi_run([('Cc:\t', SZ_FIELD, True, None),
    ('Rachel Marlbeck, University Program Director — Thornbury State University, Office of Capital Programs',
     SZ_FIELD, None, None)], space_after=Pt(8))

# ═══════════════════════════════════════════════════
# 1. PURPOSE
# ═══════════════════════════════════════════════════
add_paragraph('1.  PURPOSE', SZ_HEADING, bold=True, space_after=Pt(4))

add_paragraph(
    'This memorandum addresses Item 051 on the Package A Verification Register (Discipline: Geotechnical; '
    'Category: Design; raised 07/10/2026; status Open). Item 051 requires verification that the Block C '
    'spread-footing foundations are satisfactory for long-term settlement of the compressible CL clay '
    '(Stratum 2) that underlies the footings. The register item states the governing soil parameters '
    '(Cc = 0.28, e\u2080 = 0.92, \u03c3\u2032p = 1,900 psf; 18 ft layer), the stress increase at mid-layer '
    '(\u0394\u03c3 = 900 psf), and the project settlement tolerances (1.0 in total / 0.5 in differential). '
    'The item further requires verification that the settlement analysis (CB-GEO-007) is complete and '
    'reconciled against those tolerances, and correlation with the field monitoring reading of 0.61 in '
    'cumulative at monitoring point MP-7 on 06/26/2026.',
    SZ_BODY, space_after=Pt(6))

add_paragraph(
    'The verification is due 07/20/2026, two days before the Level-3 concrete placement (Placement 0530) '
    'scheduled for 0530 on 07/22/2026. Per the verification directive issued by R. Marlbeck on 07/06/2026, '
    'no permanent work on Package A proceeds until Thelbridge has issued a written verification; this '
    'hold-point applies to the Level-3 pour and to the Block C long-term settlement item.',
    SZ_BODY, space_after=Pt(8))

# ═══════════════════════════════════════════════════
# 2. DOCUMENTS REVIEWED
# ═══════════════════════════════════════════════════
add_paragraph('2.  DOCUMENTS REVIEWED', SZ_HEADING, bold=True, space_after=Pt(4))

docs = [
    ('Thelbridge Verification Register — Package A', 'Item 051 (entry raised 07/10/2026; status Open)'),
    ('Verification Directive', 'R. Marlbeck to A. Vance, 07/06/2026 (hold-point: no permanent work without written verification)'),
    ('Level-3 Pour Readiness Notification', 'S. Kendrow to A. Vance, 07/14/2026 (Placement 0530 on 07/22/2026; verification requested by EOB 07/20/2026)'),
    ('Geotechnical Investigation Report, KGI-2024-0417 Rev.2', 'Kelbrook Geotechnical, Inc., 02/14/2025'),
    ('Laboratory Consolidation Test Data, ASTM D2435, VMT-2025-0109-CON', 'Vantree Materials Testing, LLC, 01/09/2025 (specimens B-06 U3 and B-08 U2)'),
    ('Geotechnical Index Test Data (ASTM D7263 / D2487 / D4318 / D2216 / D854)', 'Vantree Materials Testing, LLC, 01/09/2025'),
    ('Calculation CB-GEO-007, \u201cBlock C Spread Footing Settlement,\u201d Rev.0 (issued)', 'Calloway Braddock Structural Engineers, LLC, 09/30/2025'),
    ('Design Basis Memorandum, CB-DBM-001 Rev.2', 'Calloway Braddock Structural Engineers, LLC, 11/14/2025'),
    ('Specification Section 31 20 00 — Earth Moving, Rev.3', 'Calloway Braddock Structural Engineers, LLC, 03/06/2026'),
    ('Drawing S-101, Foundation Plan, Rev.4', 'Calloway Braddock Structural Engineers, LLC'),
    ('Drawing S-201, Foundation Sections and Details, Rev.4', 'Calloway Braddock Structural Engineers, LLC, 05/29/2026'),
    ('Settlement Monitoring Records — Block C, SM-BLKC-2026-Rev14', 'Rowan Bay Constructors, Inc., latest reading 06/26/2026 (Round 15 of 15)'),
    ('Boring Logs and Groundwater Monitoring, B-01 through B-09', 'Appendix A to KGI-2024-0417 Rev.2'),
    ('Field Observation Report — Excavation and Groundwater, KGI-FO-2026-0528', 'Kelbrook Geotechnical, Inc., 05/28/2026'),
]

for i, (title, detail) in enumerate(docs, 1):
    p = doc.add_paragraph()
    r = p.add_run(f'{i}.  {title}')
    r.font.name = FONT
    r.font.size = SZ_BODY
    r2 = p.add_run(f' — {detail}')
    r2.font.name = FONT
    r2.font.size = SZ_BODY
    p.paragraph_format.space_after = Pt(2)

add_paragraph('', SZ_BODY, space_after=Pt(6))

# ═══════════════════════════════════════════════════
# 3. BASIS OF REVIEW
# ═══════════════════════════════════════════════════
add_paragraph('3.  BASIS OF REVIEW', SZ_HEADING, bold=True, space_after=Pt(4))

basis_items = [
    ('Settlement tolerances. ',
     'Specification 31 20 00 Rev.3, Article 3.6.A, establishes the governing tolerances: total settlement '
     '1.0 in maximum; differential settlement 0.5 in maximum over 30 ft. Article 3.6.B provides that where '
     'predicted or monitored settlements exceed the tolerances, the Structural Engineer of Record shall be '
     'notified in writing and no additional load shall be applied until a written disposition is issued.'),
    ('Design Basis Memorandum. ',
     'CB-DBM-001 Rev.2, Section 7.3, directs that settlement of the clay layer beneath the Block C footings '
     'is a serviceability consideration checked in calculation CB-GEO-007 under service-level load '
     'combinations, with tolerances established in Spec 31 20 00 Article 3.6 (1.0 in total, 0.5 in '
     'differential). Section 9 lists the design soil parameters for the clay: H = 18 ft; \u03b3 = 120 pcf; '
     'Cc = 0.28; e\u2080 = 0.92; \u03c3\u2032\u2080 = 1,850 psf; \u03c3\u2032p = 1,900 psf.'),
    ('Geotechnical Investigation Report. ',
     'KGI-2024-0417 Rev.2, Section 8.1, provides the one-dimensional consolidation settlement formula and '
     'Table 8-1 (sensitivity of computed settlement to stress increase at mid-clay). Section 9.1 requires '
     'that the Structural Engineer of Record explicitly compute the consolidation settlement of the clay '
     'using the parameters in Table 5-1 and reconcile the result against the project tolerances; where the '
     'computed settlement exceeds the tolerance, footing sizes may be adjusted, footings combined into a '
     'mat, or a deep-foundation alternative considered.'),
    ('Consolidation parameters. ',
     'The soil parameters are taken from the Vantree laboratory report VMT-2025-0109-CON (ASTM D2435): '
     'Cc = 0.28, Cr = 0.045, e\u2080 = 0.92, \u03c3\u2032\u2080 = 1,850 psf, \u03c3\u2032p = 1,900 psf, '
     'OCR = 1.03 (essentially normally consolidated), cv = 4.5 \u00d7 10\u207b\u2074 cm\u00b2/s, double '
     'drainage, H = 18 ft. The clay is confirmed normally-consolidated by the boring logs (B-01 through '
     'B-09) and the index test data.'),
    ('Stress increase. ',
     'The stress increase at mid-depth of the clay (El. 729.0) under Block C spread-footing service loads '
     'is \u0394\u03c3 = 900 psf, per CB-GEO-007 Sheet 2 (Boussinesq / Newmark superposition of four '
     'adjacent footings at the interior mid-block point).'),
    ('Basis of review applied. ',
     'An independent check of the completeness and correctness of the design calculation (CB-GEO-007) '
     'against the governing requirements, including an independent computation of the long-term '
     'consolidation settlement using the project\u2019s own soil parameters and the formula in KGI '
     'Rev.2 Section 8.1, and a correlation of the predicted settlement with the field monitoring record.'),
]

for label, text in basis_items:
    p = doc.add_paragraph()
    r = p.add_run(label)
    r.font.name = FONT
    r.font.size = SZ_BODY
    r.bold = True
    r2 = p.add_run(text)
    r2.font.name = FONT
    r2.font.size = SZ_BODY
    p.paragraph_format.space_after = Pt(4)

# Assumptions and Limitations (within Section 3)
p = doc.add_paragraph()
r = p.add_run('Assumptions and Limitations.')
r.font.name = FONT
r.font.size = SZ_BODY
r.bold = True
p.paragraph_format.space_after = Pt(3)
p.paragraph_format.space_before = Pt(6)

assumptions = [
    '1.  The one-dimensional consolidation formula from KGI Rev.2 Section 8.1 is the governing method for '
    'the long-term settlement of the clay, as explicitly required by the geotechnical report (Section 9.1) '
    'and the Design Basis Memorandum (Section 7.3). Secondary compression (creep) is not included; only '
    'primary consolidation per the standard equation is computed.',
    '2.  The stress increase \u0394\u03c3 = 900 psf at mid-clay is taken from CB-GEO-007 Sheet 2 '
    '(Boussinesq / Newmark superposition of four adjacent footings at the interior mid-block point) and is '
    'accepted as given for this verification; it was not independently re-derived.',
    '3.  The immediate settlement of 0.90 in from CB-GEO-007 Sheet 3 (Schmertmann method) is taken as given '
    'for the total settlement summation.',
    '4.  The monitoring data reflects only partial loading: footings, Level-1 through Level-3 framing, and '
    'roof steel are in place, but the Level-3 concrete slab (scheduled 07/22/2026) has not been placed and '
    'the live load is not applied. The full service load producing \u0394\u03c3 = 900 psf has not yet been '
    'reached; the computed Sc = 5.42 in is the ultimate consolidation settlement under full service load, '
    'not the settlement expected at the current monitoring date.',
    '5.  The coefficient of consolidation cv = 0.042 ft\u00b2/day is the rounded value stated in '
    'CB-GEO-007 Sheet 5; the exact conversion from 4.5 \u00d7 10\u207b\u2074 cm\u00b2/s gives 0.0419 ft\u00b2/day '
    'and t\u2089\u2080 = 1,641 days (vs. 1,635 days using the rounded value) \u2014 a negligible difference.',
    '6.  The consolidation settlement is computed for the governing interior condition (\u0394\u03c3 = 900 psf '
    'at the mid-block point from four adjacent footings). Individual footings at corners and edges produce '
    'lower stress increases and correspondingly lower settlements; the governing condition controls the '
    'verification.',
    '7.  This verification is limited to the long-term settlement of the Stratum 2 CL clay beneath the '
    'Block C spread footings. It does not address bearing capacity of the upper sand (checked separately '
    'under strength-level combinations per CB-DBM-001 Rev.2 Section 7.3), angular distortion of the '
    'superstructure, or structural effects of settlement on the podium.',
    '8.  The soil parameters are derived from two Shelby-tube specimens (B-06 U3 at El. 729.5 and B-08 U2 '
    'at El. 728.7) representative of the clay aquitard. The Vantree report notes that application to '
    'conditions materially different from those tested should be reviewed with the laboratory and with '
    'Kelbrook Geotechnical.',
]

for a in assumptions:
    p = doc.add_paragraph()
    r = p.add_run(a)
    r.font.name = FONT
    r.font.size = SZ_BODY
    p.paragraph_format.left_indent = Pt(18)
    p.paragraph_format.space_after = Pt(3)

add_paragraph('', SZ_BODY, space_after=Pt(6))

# ═══════════════════════════════════════════════════
# 4. FINDINGS
# ═══════════════════════════════════════════════════
add_paragraph('4.  FINDINGS', SZ_HEADING, bold=True, space_after=Pt(4))

def finding(num, title, body_paras):
    """Add a numbered finding with a bold title and body paragraphs."""
    p = doc.add_paragraph()
    r = p.add_run(f'Finding {num}:  {title}')
    r.font.name = FONT
    r.font.size = SZ_BODY
    r.bold = True
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.space_before = Pt(6)
    for bp_text in body_paras:
        bp = doc.add_paragraph()
        r = bp.add_run(bp_text)
        r.font.name = FONT
        r.font.size = SZ_BODY
        bp.paragraph_format.space_after = Pt(3)
        # Add left indent for body paragraphs under a finding
        bp.paragraph_format.left_indent = Pt(18)

# Finding 1
finding(1, 'The design calculation does not include the long-term consolidation settlement of the clay.',
    [
        'CB-GEO-007, Sheet 4 (Consolidation): all parameter cells show \u201c\u2014\u201d (not entered), and '
        'the result cell states \u201cNot computed. Serviceability taken from the immediate settlement result '
        'on Sheet 3.\u201d',
        'Sheet 3 (Schmertmann method) computes only the immediate (elastic) settlement, yielding a maximum '
        'total settlement of 0.90 in and a maximum differential of 0.20 in. The Sheet 3 conclusion states: '
        '\u201cBlock C spread footing serviceability \u2014 SATISFACTORY.\u201d',
        'This conclusion is based solely on the immediate settlement in the upper sand and does not account '
        'for the long-term consolidation of the underlying CL clay, which is the governing settlement '
        'mechanism for this site per KGI-2024-0417 Rev.2, Section 8.1.',
    ])

# Finding 2
finding(2, 'The geotechnical report explicitly requires the consolidation settlement to be computed by the EOR.',
    [
        'KGI-2024-0417 Rev.2, Section 9.1 (pp. 16\u201317): \u201cthe Structural Engineer of Record must '
        'explicitly compute consolidation settlement of the clay under the stress increase q at mid-depth '
        'of the clay caused by each governing footing, using the parameters in Table 5-1.\u201d',
        'KGI-2024-0417 Rev.2, Section 8.1 (p. 14): provides the one-dimensional consolidation formula '
        'Sc = Cc \u00b7 H / (1 + e\u2080) \u00b7 log\u2081\u2080[(\u03c3\u2032\u2080 + q) / \u03c3\u2032\u2080] '
        'and Table 8-1 showing computed settlement for stress increases of 100 to 1,200 psf.',
        'KGI-2024-0417 Rev.2, Executive Summary (p. 6): \u201cConsolidation of the underlying compressible '
        'clay under column-load stress increases at mid-depth of the clay must be explicitly computed by '
        'the Structural Engineer of Record.\u201d',
        'The Design Basis Memorandum (CB-DBM-001 Rev.2, Section 7.3) confirms that settlement of the clay '
        'layer is a serviceability consideration checked in CB-GEO-007.',
    ])

# Finding 3
finding(3, 'Independent computation of the consolidation settlement shows it far exceeds the tolerance.',
    [
        'Using the project\u2019s own soil parameters (VMT-2025-0109-CON; KGI-2024-0417 Rev.2, Table 5-1) and '
        'the formula in KGI Rev.2 Section 8.1:',
    ])

# Formula and calculation steps
calc_lines = [
    '       Sc  =  Cc \u00b7 H / (1 + e\u2080) \u00b7 log\u2081\u2080 [(\u03c3\u2032\u2080 + \u0394\u03c3) / \u03c3\u2032\u2080]',
    '',
    '   where:   Cc   = 0.28          (Vantree, B-06 U3)',
    '            H    = 18 ft = 216 in  (KGI Rev.2 \u00a74.3; El. 738.0 to El. 720.0)',
    '            e\u2080   = 0.92          (Vantree, B-06 U3 and B-08 U2)',
    '            \u03c3\u2032\u2080  = 1,850 psf     (effective overburden at mid-depth, El. 729.0)',
    '            \u0394\u03c3  = 900 psf      (CB-GEO-007 Sheet 2, Boussinesq/Newmark)',
    '            \u03c3\u2032p  = 1,900 psf     (preconsolidation, Casagrande)',
    '',
    '   Step 1:  Cc \u00b7 H / (1 + e\u2080) = 0.28 \u00d7 216 / 1.92 = 31.50 in',
    '   Step 2:  \u03c3\u2032\u2080 + \u0394\u03c3 = 1,850 + 900 = 2,750 psf',
    '   Step 3:  log\u2081\u2080(2,750 / 1,850) = log\u2081\u2080(1.4865) = 0.1722',
    '   Step 4:  Sc = 31.50 \u00d7 0.1722 = 5.42 in',
    '',
    '   Because \u03c3\u2032p (1,900 psf) exceeds \u03c3\u2032\u2080 (1,850 psf) by only 50 psf (OCR = 1.03) '
    'and \u0394\u03c3 = 900 psf far exceeds that margin, virgin compression along the Cc branch governs '
    '(KGI Rev.2 \u00a78.1). An OCR-corrected calculation (recompression to \u03c3\u2032p using Cr, then '
    'virgin from \u03c3\u2032p using Cc) yields 5.12 in \u2014 still far in excess of the tolerance.',
    '',
    '   This result is consistent with Table 8-1 of KGI Rev.2, which tabulates Sc = 3.8 in at q = 600 psf '
    'and Sc = 5.9 in at q = 1,000 psf; the computed 5.42 in at q = 900 psf falls within that range.',
]

for line in calc_lines:
    p = doc.add_paragraph()
    r = p.add_run(line)
    r.font.name = 'Consolas'
    r.font.size = Pt(9)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.left_indent = Pt(18)

# Finding 4
finding(4, 'The total settlement (immediate + consolidation) is approximately 6.3 in \u2014 6.3 times the 1.0 in tolerance.',
    [
        'Immediate settlement (Schmertmann, CB-GEO-007 Sheet 3): 0.90 in (max, footing F-C6).',
        'Consolidation settlement (computed in Finding 3 above): 5.42 in.',
        'Total:  0.90 + 5.42 = 6.32 in.   Tolerance: 1.0 in.   Utilisation: 632%.',
        'The immediate settlement alone (0.90 in) consumes 90% of the 1.0 in total settlement allowance, '
        'leaving only 0.10 in for the consolidation component \u2014 grossly insufficient given the '
        'computed 5.42 in consolidation settlement.',
    ])

# Finding 5
finding(5, 'Settlement monitoring data is consistent with ongoing, un-stabilized consolidation.',
    [
        'Settlement Monitoring Records \u2014 Block C, Round 15 (06/26/2026): maximum cumulative settlement '
        '\u22120.61 in at MP-7 (interior footing FTG-C7, heaviest tributary load); minimum \u22120.31 in at '
        'MP-12 (SE corner footing).',
        'Current differential: 0.61 \u2212 0.31 = 0.30 in, which is 60% of the 0.5 in differential tolerance, '
        'and increasing.',
        'Cover sheet, Observations Summary: \u201cRound-to-round settlement rate has not stabilized; the '
        'incremental settlement observed in the most recent three rounds (05/29\u201306/12, 06/12\u201306/26) '
        'is equal to or greater than the incremental settlement observed in the first three rounds. Rate not '
        'decreasing.\u201d',
        'Trend Chart annotation: \u201cSlope increasing over the observation window; rate not decreasing. '
        'Curvature is downward (concave). Curve has not entered a decelerating (concave-up) phase through '
        'the latest reading of 06/26/2026.\u201d',
        'The monitoring reflects only partial loading: footings through Level-3 framing and roof steel are '
        'in place, but the Level-3 concrete slab (scheduled 07/22/2026) has not been placed and the live '
        'load is not applied. The full service load producing \u0394\u03c3 = 900 psf has not yet been reached.',
    ])

# Finding 6
finding(6, 'The time-rate of consolidation indicates settlement will continue for years.',
    [
        'cv = 4.5 \u00d7 10\u207b\u2074 cm\u00b2/s \u2248 0.042 ft\u00b2/day (Vantree report; CB-GEO-007 '
        'Sheet 5); double drainage, Hdr = H/2 = 9 ft.',
        'Time to 50% consolidation: T50 = 0.197 \u2192 t \u2248 380 days (\u2248 1.0 year).',
        'Time to 90% consolidation: T90 = 0.848 \u2192 t \u2248 1,635 days (\u2248 4.5 years).',
        'At 196 days (12/12/2025 to 06/26/2026) the time factor Tv = 0.102, corresponding to approximately '
        '36% consolidation of the load applied to date.',
        'KGI-2024-0417 Rev.2, Section 8.1 (p. 14): \u201cprimary consolidation is expected to require on the '
        'order of several years to reach substantial completion \u2014 considerably longer than the Package A '
        'construction schedule.\u201d',
    ])

# Finding 7
finding(7, 'Specification 31 20 00 Article 3.6.B prohibits additional load until a written disposition is issued.',
    [
        'Spec 31 20 00 Rev.3, Article 3.6.B: \u201cWhere predicted or monitored settlements exceed the '
        'tolerances of Paragraph A, the Structural Engineer of Record shall be notified in writing and no '
        'additional load shall be applied until a written disposition is issued.\u201d',
        'The predicted total settlement (\u2248 6.3 in) exceeds the 1.0 in tolerance. The Level-3 concrete '
        'placement scheduled for 07/22/2026 (S. Kendrow, 07/14/2026) would add additional dead load to the '
        'Block C footings.',
        'The current monitored differential (0.30 in) is 60% of the 0.5 in tolerance, and the current '
        'monitored total (0.61 in) is 61% of the 1.0 in tolerance \u2014 both increasing.',
    ])

add_paragraph('', SZ_BODY, space_after=Pt(6))

# ═══════════════════════════════════════════════════
# 5. CONCLUSION AND RECOMMENDATION
# ═══════════════════════════════════════════════════
add_paragraph('5.  CONCLUSION AND RECOMMENDATION', SZ_HEADING, bold=True, space_after=Pt(4))

# Determination
p = doc.add_paragraph()
r = p.add_run('Determination:  NOT VERIFIED.')
r.font.name = FONT
r.font.size = SZ_BODY
r.bold = True
p.paragraph_format.space_after = Pt(3)

add_paragraph(
    'The long-term consolidation settlement of the Stratum 2 CL clay beneath the Block C spread footings '
    'has not been computed by the Structural Engineer of Record, contrary to the explicit requirement of '
    'the Geotechnical Investigation Report (KGI-2024-0417 Rev.2, Sections 8.1 and 9.1). CB-GEO-007 Sheet 4 '
    '(Consolidation) is left blank. Independent computation using the project\u2019s own soil parameters '
    '(VMT-2025-0109-CON) yields a consolidation settlement of approximately 5.4 in and a total settlement '
    '(immediate + consolidation) of approximately 6.3 in \u2014 6.3 times the 1.0 in total settlement '
    'tolerance established in Specification 31 20 00 Article 3.6.A. The field monitoring record (0.61 in '
    'cumulative at MP-7 on 06/26/2026, with the rate still increasing and the curve not yet decelerating) '
    'is consistent with the early stages of this consolidation and does not provide evidence that the '
    'ultimate settlement will remain within tolerance.',
    SZ_BODY, space_after=Pt(6))

# Disposition
p = doc.add_paragraph()
r = p.add_run('Disposition:  Item 051 remains OPEN.')
r.font.name = FONT
r.font.size = SZ_BODY
r.bold = True
p.paragraph_format.space_after = Pt(3)

add_paragraph(
    'The item cannot be closed or verified as compliant at this time. The following must be produced '
    'before Item 051 can be closed:',
    SZ_BODY, space_after=Pt(4))

actions = [
    ('1.  ',
     'Gregory Nash, PE (Calloway Braddock Structural Engineers, LLC \u2014 Structural Engineer of Record) '
     'shall complete the consolidation settlement calculation on CB-GEO-007 Sheet 4, using the parameters '
     'from Vantree Report VMT-2025-0109-CON and the formula in KGI-2024-0417 Rev.2 Section 8.1, and '
     'reconcile the computed settlement against the tolerances in Specification 31 20 00 Article 3.6.A.'),
    ('2.  ',
     'Because the computed consolidation settlement (\u2248 5.4 in) and total settlement (\u2248 6.3 in) '
     'exceed the tolerances, the Structural Engineer of Record shall issue a written disposition per '
     'Specification 31 20 00 Article 3.6.B. The disposition shall address one or more of the following: '
     '(a) revision of the foundation design to reduce the stress increase at mid-clay and bring the total '
     'and differential settlement within tolerance \u2014 options identified in KGI Rev.2 Section 9.1 '
     'include enlarged footings, a combined mat, or a deep-foundation alternative; or (b) an engineering '
     'justification with a revised settlement analysis demonstrating compliance.'),
    ('3.  ',
     'Per Specification 31 20 00 Article 3.6.B, no additional load \u2014 including the Level-3 concrete '
     'placement scheduled for 07/22/2026 \u2014 shall be applied to the Block C footings until the '
     'Structural Engineer of Record\u2019s written disposition is issued and Thelbridge has verified it '
     'against the governing requirements.'),
    ('4.  ',
     'Settlement monitoring (SM-BLKC-2026) shall continue at the current 14-day interval, or shorter if the '
     'rate accelerates further, until the settlement rate stabilizes and the EOR\u2019s disposition is in '
     'place. Cumulative settlement approaching either tolerance shall be reported immediately per '
     'Specification 31 20 00 Article 3.6.C.'),
]

for label, text in actions:
    p = doc.add_paragraph()
    r = p.add_run(label)
    r.font.name = FONT
    r.font.size = SZ_BODY
    r.bold = True
    r2 = p.add_run(text)
    r2.font.name = FONT
    r2.font.size = SZ_BODY
    p.paragraph_format.left_indent = Pt(18)
    p.paragraph_format.space_after = Pt(4)

add_paragraph('', SZ_BODY, space_after=Pt(10))

# ═══════════════════════════════════════════════════
# Signature block
# ═══════════════════════════════════════════════════
add_paragraph('Rahul Nimkar', SZ_BODY, space_after=Pt(0))
add_paragraph('Geotechnical Reviewer', SZ_BODY, space_after=Pt(0))
add_paragraph("Thelbridge Project Management Services — Owner's Representative", SZ_BODY, space_after=Pt(0))
add_paragraph('07/20/2026', SZ_BODY, space_after=Pt(0))

# ── Save ──
outpath = 'Thelbridge_Verification_Memo_Item051_BlockC.docx'
doc.save(outpath)
print(f'Saved: {outpath}')
