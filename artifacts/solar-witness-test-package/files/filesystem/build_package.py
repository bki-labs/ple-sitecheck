#!/usr/bin/env python3
"""Build Municipal_Witness_Test_Package.docx."""
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

doc = Document()

# ---- base styles ----
normal = doc.styles['Normal']
normal.font.name = 'Calibri'
normal.font.size = Pt(10.5)

def set_cell_bg(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), hexcolor)
    tcPr.append(shd)

def add_heading(text, level=1):
    h = doc.add_heading(text, level=level)
    for r in h.runs:
        r.font.color.rgb = RGBColor(0x1F, 0x38, 0x64)
    return h

def para(text, bold=False, italic=False, size=None, space_after=6):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold = bold
    r.italic = italic
    if size:
        r.font.size = Pt(size)
    p.paragraph_format.space_after = Pt(space_after)
    return p

def bullet(text, bold_lead=None):
    p = doc.add_paragraph(style='List Bullet')
    if bold_lead:
        r = p.add_run(bold_lead)
        r.bold = True
        p.add_run(text)
    else:
        p.add_run(text)
    p.paragraph_format.space_after = Pt(3)
    return p

def kv_table(rows, col_widths=None):
    """rows: list of (label, value)"""
    t = doc.add_table(rows=0, cols=2)
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.LEFT
    for label, value in rows:
        row = t.add_row().cells
        row[0].text = ''
        rp = row[0].paragraphs[0]
        rr = rp.add_run(label)
        rr.bold = True
        rr.font.size = Pt(9.5)
        set_cell_bg(row[0], 'EAEFF7')
        row[1].text = ''
        vp = row[1].paragraphs[0]
        vr = vp.add_run(str(value))
        vr.font.size = Pt(9.5)
    if col_widths:
        for r in t.rows:
            for i, w in enumerate(col_widths):
                r.cells[i].width = Inches(w)
    return t

def grid_table(headers, data, col_widths=None, header_bg='1F3864'):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.LEFT
    hdr = t.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = ''
        p = hdr[i].paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.size = Pt(9)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        set_cell_bg(hdr[i], header_bg)
    for rowdata in data:
        cells = t.add_row().cells
        for i, val in enumerate(rowdata):
            cells[i].text = ''
            p = cells[i].paragraphs[0]
            r = p.add_run(str(val))
            r.font.size = Pt(9)
    if col_widths:
        for r in t.rows:
            for i, w in enumerate(col_widths):
                r.cells[i].width = Inches(w)
    return t

# =====================================================================
# HEADER / TITLE BLOCK
# =====================================================================
p = doc.add_paragraph()
r = p.add_run('ALLENIOM UTILITIES — DER PROGRAM OFFICE')
r.bold = True
r.font.size = Pt(11)
r.font.color.rgb = RGBColor(0x1F, 0x38, 0x64)
p.paragraph_format.space_after = Pt(2)

p = doc.add_paragraph()
r = p.add_run('4200 Veldmere Boulevard, Halston, Alleron 01HA  ·  (612) 555-0100  ·  alleniom.com')
r.font.size = Pt(8.5)
r.font.color.rgb = RGBColor(0x60, 0x60, 0x60)
p.paragraph_format.space_after = Pt(10)

p = doc.add_paragraph()
r = p.add_run('MUNICIPAL WITNESS-TEST PACKAGE')
r.bold = True
r.font.size = Pt(16)
r.font.color.rgb = RGBColor(0x1F, 0x38, 0x64)
p.paragraph_format.space_after = Pt(2)

p = doc.add_paragraph()
r = p.add_run('Witness-test scope & scheduling for the municipal commissioning batch, and the list of arrays the '
              'System Operations Center can be asked to release — as the record stands on 07/14/2025, ahead of the '
              '08/15/2025 Alleron Municipal League response.')
r.italic = True
r.font.size = Pt(9.5)
p.paragraph_format.space_after = Pt(10)

kv_table([
    ('Document', 'Municipal Witness-Test Package (Municipal_Witness_Test_Package.docx)'),
    ('Determination date', '07/14/2025'),
    ('Prepared for', 'Standards Engineering — Evan Solberg (CEL owner; witness-test & waiver procedure owner)'),
    ('Prepared by', 'DER Program Office — Commissioning (case tracking, OpenProject project “DER Program Backlog Review”)'),
    ('Case tracking', 'Project id 3 (DER Program Backlog Review); Work package #45 “Process the municipal witness-test '
                      'witness-test waiver batch” — status Closed (determination recorded; scheduling items #47, #48 logged)'),
    ('Batch covered by', 'Municipal commissioning checklists Checklist_Cravenwood_High.pdf through '
                         'Checklist_Tresbay_Community_Center.pdf; DER Program commissioning records (case tracking + commissioning wiki)'),
    ('Governing rule', 'Witness Test & Waiver Procedure, ENG-PRC-014 Rev 3 (04/30/2025)'),
    ('Equipment reference', 'Certified Equipment List, CEL-2025-Q2 (published 04/30/2025; supersedes CEL-2024-Q4)'),
], col_widths=[1.6, 5.0])

doc.add_paragraph().paragraph_format.space_after = Pt(2)

# =====================================================================
# 1. PURPOSE
# =====================================================================
add_heading('1. Purpose and scope of this package', 1)
para('This package responds to the Standards Engineering request for (a) the witness-test scope and scheduling '
     'package for the municipal arrays that need an on-site witness test, and (b) the list of arrays the System '
     'Operations Center (SOC) can be asked to release, as the record stands on 07/14/2025. For every array still in '
     'the municipal commissioning batch on that date, it states whether the inverter (power conversion equipment) '
     'actually installed is carried on the current Certified Equipment List (CEL-2025-Q2), gives the basis for that '
     'call, and — for each array that is NOT carried — sets out the witness tests to be performed, their basis, who '
     'performs and who witnesses them, and what must be on file first.')
para('The waiver disposition for the carried arrays is reserved to Standards Engineering and is NOT made in this '
     'package. This package makes the eligibility (carriage) determination and the witness-test scheduling; the '
     'signed waiver (or, for the not-carried arrays, the signed witness-test record) is a separate, later act.',
     bold=False, italic=True)

# =====================================================================
# 2. GOVERNING DOCUMENTS
# =====================================================================
add_heading('2. Governing documents and hierarchy', 1)
para('The documents below govern this determination. Where the commissioning checklists and the governing standards '
     'differ, the standards and the current CEL control; the checklists are field records, not eligibility decisions '
     '(each checklist expressly reserves the witness-test disposition to Standards Engineering).')
grid_table(
    ['Document', 'Revision / date', 'Role in this determination'],
    [
        ['Witness Test & Waiver Procedure (ENG-PRC-014)', 'Rev 3, 04/30/2025',
         'Controlling rule. §3 waiver-eligibility (current CEL only); §4.1 lookup; §4.2 schedule & test scope; §4.3 documentation/PTO.'],
        ['Certified Equipment List (CEL-2025-Q2)', 'Published 04/30/2025',
         'The current CEL edition. Sole reference for carriage. Supersedes CEL-2024-Q4.'],
        ['Certified Equipment List (CEL-2024-Q4) — SUPERSEDED', 'Published 10/31/2024',
         'Historical only. Does NOT confer waiver eligibility (ENG-PRC-014 §3 corollary 3). Cited by the Holcott checklist footnote.'],
        ['DER Interconnection Standard (DIS-01)', 'Rev 4, 03/01/2024',
         'DER classes; Table 5-1 Category 2 (500 kW–1 MW) protection via certified inverter; §6 monitoring/control; §8 records.'],
        ['Telemetry & Communications Standard (TCS-02)', 'Rev 1, 06/01/2021',
         '§5: no PTO without live utility-owned RTU/SCADA telemetry for ≥500 kW. PTO condition for the SOC release list.'],
        ['Municipal commissioning checklists (6)', '06/15/2025–06/24/2025',
         'Field commissioning records (construction, protection, grounding, labeling, telemetry, witness-test pre-mark).'],
        ['OpenProject case #45 (DER Program Backlog Review)', 'Created 06/27/2025',
         'Case tracking record. States Tresbay withdrew 07/09/2025; batch determination & scheduling items logged here.'],
    ],
    col_widths=[2.2, 1.5, 2.9])

doc.add_paragraph().paragraph_format.space_after = Pt(2)

# =====================================================================
# 3. BATCH SCOPE
# =====================================================================
add_heading('3. Batch scope as of 07/14/2025', 1)
para('The batch is the six municipal commissioning checklists filed from Checklist_Cravenwood_High.pdf through '
     'Checklist_Tresbay_Community_Center.pdf. The case record (OpenProject work package #45) states that Tresbay '
     'Community Center withdrew its request on 07/09/2025 and is out of this batch. No other array in the batch '
     'appears on the Withdrawal Notice Log, the on-hold queue, or the existing-DER (in-service) register; the '
     'remaining five are construction-complete and in commissioning. Accordingly, five arrays are in scope on '
     '07/14/2025 and one is out.')
para('Nameplate and class. Every array in this batch is a commercial small-scale DER in the 500 kW–1 MW band, which '
     'DIS-01 Rev 4 Table 5-1 places in Category 2 and which brings each site into ENG-PRC-014 §2 scope (commercial '
     'small-scale 500 kW–1 MW) and into TCS-02 scope (≥500 kW requires utility-owned RTU/SCADA telemetry). The '
     'nameplate figures below are read from each checklist cover sheet; the inverter count is noted where the '
     'checklist states it. Units: kW AC nameplate at the point of interconnection.')
grid_table(
    ['Array', 'Nameplate (kW AC)', 'Inverter qty', 'DIS-01 class (Table 5-1)', 'ENG-PRC-014 / TCS-02 scope'],
    [
        ['Cravenwood High School Array', '860', '— (single, per cover sheet)', 'Category 2 (500 kW–1 MW)', 'In scope'],
        ['Darnwick Elementary School Array', '640', '— (per cover sheet)', 'Category 2 (500 kW–1 MW)', 'In scope'],
        ['Holcott Public Library Array', '510', '— (single, per cover sheet)', 'Category 2 (500 kW–1 MW)', 'In scope'],
        ['Lockmere Middle School Array', '720', '4 × 180 kW (ganged AC)', 'Category 2 (500 kW–1 MW)', 'In scope'],
        ['Marden Falls WRF Array', '980', '4 × 245 kW', 'Category 2 (500 kW–1 MW)', 'In scope'],
        ['Tresbay Community Center Array', '560', '4 × 140 kW', 'Category 2 (500 kW–1 MW)', 'Out of batch (withdrew 07/09/2025)'],
    ],
    col_widths=[1.9, 1.0, 1.4, 1.4, 1.3])
grid_table(
    ['Array (site)', 'Customer / host', 'App. ID', 'Checklist (doc / date)', 'In scope 07/14/2025?', 'Basis'],
    [
        ['Cravenwood High School Array', 'Cravenwood Community SD', 'PXA-2024-0779', 'COMM-CK-CRV-HS-01 · 06/18/2025', 'Yes', 'In commissioning; no withdrawal.'],
        ['Darnwick Elementary School Array', 'Darnwick Community SD', '— (not on checklist)', 'COMM-CHK-DARN-ELEM · 06/15/2025', 'Yes', 'In commissioning; no withdrawal.'],
        ['Holcott Public Library Array', 'Town of Holcott', '— (not on checklist)', 'CX-HOL-LIB-01 · 06/17/2025', 'Yes', 'In commissioning; no withdrawal.'],
        ['Lockmere Middle School Array', 'Lockmere Community SD', 'PXA-2024-0793', 'COMM-LKM-MS-2025-06 · 06/18/2025', 'Yes', 'In commissioning; no withdrawal.'],
        ['Marden Falls WRF Array', 'City of Marden Falls', '— (not on checklist)', 'DER-CX-2025-0624-MFWRF · 06/24/2025', 'Yes', 'In commissioning; no withdrawal.'],
        ['Tresbay Community Center Array', 'Town of Tresbay', 'PXA-2025-0061', 'COMM-2025-TRB-01 · 06/18/2025', 'No', 'Withdrew its request 07/09/2025 (case #45); out of batch.'],
    ],
    col_widths=[1.55, 1.35, 1.0, 1.55, 0.75, 1.3])

doc.add_paragraph().paragraph_format.space_after = Pt(2)

# =====================================================================
# 4. CEL EDITION AND METHOD
# =====================================================================
add_heading('4. Certified Equipment List — edition and method', 1)
para('Per ENG-PRC-014 §4.1, the edition in force on the determination date is the sole reference. The current edition '
     'is CEL-2025-Q2, published 04/30/2025, which supersedes CEL-2024-Q4 (published 10/31/2024). No more recent edition '
     'has been published between 04/30/2025 and 07/14/2025 (the next scheduled edition is CEL-2025-Q3, planned '
     '07/31/2025). CEL-2025-Q2 carries two tabs — Inverters (UL 1741-SB smart-inverter models) and Power Control '
     'Systems (UL 3141 PCS assemblies). All six arrays install inverters (not PCS), so the lookup is against the '
     'Inverters tab.')
para('Method: for each array, the inverter make/model recorded on the commissioning checklist cover sheet was '
     'located (or not located) in the body of the Inverters tab of CEL-2025-Q2; the superseded CEL-2024-Q4 was '
     'consulted only to establish the history of any model not carried forward. Under ENG-PRC-014 §3 and §4.1, a '
     'listing that appears solely on a superseded edition confers no waiver eligibility (corollary 3), and '
     'front-matter footnotes or cross-references describing a prior edition are informational only (corollary 4).')
para('Protective devices: ENG-PRC-014 §3 corollary 2 requires every protective device and every inverter to be on the '
     'current CEL. For these arrays (DIS-01 Table 5-1 Category 2, 500 kW–1 MW), the interconnection protective '
     'functions are provided by the certified inverter (and/or a dedicated relay where installed); the checklists '
     'record inverter-internal protection (27/59, 81U/81O, anti-islanding, ride-through). No separately-listed '
     'protective device applies, so the inverter is the equipment whose CEL carriage governs waiver eligibility.')

add_heading('4.5 Assumptions and judgement calls', 2)
para('The following assumptions and judgement calls were made in this determination. Each is stated with the effect '
     'it has on the result.')
bullet('The edition in force on 07/14/2025 is CEL-2025-Q2 (published 04/30/2025). The next edition (CEL-2025-Q3) is '
       'planned for 07/31/2025 and is not yet published. Effect: CEL-2025-Q2 is the sole reference for carriage; if a '
       'later edition publishes before a waiver disposition or witness test is signed, carriage must be re-confirmed.',
       bold_lead='CEL edition — ')
bullet('Carriage is decided on the inverter make/model recorded on each checklist cover sheet, matched exactly '
       '(manufacturer + model) to the Inverters tab of CEL-2025-Q2 (and, for completeness, the Power Control Systems '
       'tab). Effect: a model absent from both tabs of the current edition is “not carried” regardless of prior '
       'editions or footnote references.', bold_lead='Lookup method — ')
bullet('Tresbay Community Center is treated as out of the batch because the case record (OpenProject WP #45 '
       'description) states it “withdrew its request on 07/09/2025 and is out of this batch.” Effect: the witness-test '
       'package covers five arrays, not six; no scheduling item or release entry is made for Tresbay.',
       bold_lead='Tresbay withdrawal — ')
bullet('This package makes the eligibility (carriage) determination only. It does NOT make the waiver disposition for '
       'the carried arrays. Effect: carriage is a necessary but not sufficient condition for a waiver; the signed '
       'waiver disposition remains with Standards Engineering (ENG-PRC-014 §4.1, §4.3).',
       bold_lead='Waiver disposition reserved — ')
bullet('The witness-test scope is taken at the ENG-PRC-014 §4.2 minimum (protective-function trip tests, '
       'anti-islanding, ride-through per IEEE 1547.1 / DIS-01 §6). Effect: the package states the minimum required '
       'tests; the witness engineer may direct additional points at the test, and a site-specific dedicated-relay '
       'scheme would add its elements (e.g., 25/32).', bold_lead='Test scope — ')
bullet('Live telemetry (TCS-02 §5) is treated as an independent PTO prerequisite, separate from the witness-test / '
       'waiver track. Effect: even a carried array with a signed waiver cannot receive PTO until the RTU is installed, '
       'end-to-end commissioned (TCS-02 §3.6), and presenting valid points at SCADA; this is why Cravenwood (RTU not '
       'installed) is on the release track but not yet releasable.', bold_lead='Telemetry gate — ')
bullet('Application IDs were not recorded on the Darnwick, Holcott, or Marden Falls checklists; those arrays are '
       'identified by site name and checklist document number. Effect: none — carriage turns on the inverter model, '
       'not the application ID.', bold_lead='Identification — ')
bullet('Nameplate values are taken from each checklist cover sheet (kW AC at the POI). The Lockmere and Marden Falls '
       'checklists state inverter counts (4 × 180 kW = 720 kW; 4 × 245 kW = 980 kW), which were arithmetically '
       'confirmed. Effect: confirms the Category 2 (500 kW–1 MW) classification for every array.',
       bold_lead='Nameplate arithmetic — ')

doc.add_paragraph().paragraph_format.space_after = Pt(2)

# =====================================================================
# 5. CARRIAGE DETERMINATION BY ARRAY
# =====================================================================
add_heading('5. Carriage determination by array (current CEL = CEL-2025-Q2)', 1)
grid_table(
    ['Array (nameplate kW)', 'Inverter installed', 'CEL-2025-Q2 lookup', 'Carriage call', 'Basis'],
    [
        ['Cravenwood High (860 kW)', 'Solmery Power SM-215K-3P',
         'CARRIED — Inverters tab: 215 kW, UL 1741-SB, eff. 11/18/2024',
         'Carried (waiver-eligible path)',
         'ENG-PRC-014 §3/§4.1; model present in body of current CEL.'],
        ['Darnwick Elementary (640 kW)', 'Arvexa PV-750',
         'NOT CARRIED — no Arvexa model on Inverters or PCS tabs; absent from superseded CEL-2024-Q4 too',
         'Not carried (witness test required)',
         'ENG-PRC-014 §3/§4.1; model not in body of current CEL → ineligible.'],
        ['Holcott Public Library (510 kW)', 'Selvix SV-720',
         'NOT CARRIED on CEL-2025-Q2; was an initial listing on superseded CEL-2024-Q4 only, removed at Q2 republication',
         'Not carried (witness test required)',
         'ENG-PRC-014 §3 corollary 3 & 4; superseded-edition listing confers no eligibility.'],
        ['Lockmere Middle (720 kW)', 'Torvane Electric TE-180K',
         'CARRIED — Inverters tab: 180 kW, UL 1741-SB, eff. 12/09/2024',
         'Carried (waiver-eligible path)',
         'ENG-PRC-014 §3/§4.1; model present in body of current CEL.'],
        ['Marden Falls WRF (980 kW)', 'Solmery Power SM-245K-3P',
         'CARRIED — Inverters tab: 245 kW, UL 1741-SB, eff. 01/27/2025',
         'Carried (waiver-eligible path)',
         'ENG-PRC-014 §3/§4.1; model present in body of current CEL.'],
    ],
    col_widths=[1.55, 1.35, 1.95, 1.2, 1.35])

para('')
p = doc.add_paragraph()
r = p.add_run('Note on the checklist pre-marks: ')
r.bold = True
p.add_run('All five in-scope checklists were pre-marked “witness test: waiver eligible,” in most cases as a '
           'copy-forward from a municipal batch disposition. For Darnwick and Holcott that pre-mark is not supported '
           'by the equipment record — the installed inverter is not on the current CEL — so the pre-mark is reversed '
           'to “witness test required” here. Each checklist itself reserves the final witness-test disposition to '
           'Standards Engineering.', )
r = p.runs[-1]
r.font.size = Pt(9.5)

doc.add_paragraph().paragraph_format.space_after = Pt(2)

# =====================================================================
# 6. WITNESS-TEST SCOPE & SCHEDULING (NOT CARRIED)
# =====================================================================
add_heading('6. Witness-test scope and scheduling package — arrays NOT carried on the current CEL', 1)
para('Two in-scope arrays are not carried on CEL-2025-Q2 and therefore require an on-site witness test before '
     'Permission to Operate (PTO): Darnwick Elementary School Array and Holcott Public Library Array. The scope, '
     'basis, performers, witnesses, and prerequisites below are the same for both and are stated once, then applied '
     'to each array. ENG-PRC-014 §4.2 is the controlling clause.')

add_heading('6.1 Tests to be performed and their basis', 2)
para('Per ENG-PRC-014 §4.2, the on-site witness test is performed per IEEE 1547.1 and includes, at minimum:')
bullet('Protective-function trip tests against the approved settings sheet — over/undervoltage (27/59), '
       'over/underfrequency (81U/81O), and the trip points and timings on the approved settings sheet (and, where a '
       'dedicated relay is installed, its 25/32 elements).', bold_lead='Protective-function trip tests — ')
bullet('Anti-islanding function test per IEEE 1547.1 (open-utility-condition trip within the specified window).',
       bold_lead='Anti-islanding test — ')
bullet('Voltage and frequency ride-through verifications against the approved settings sheet '
       '(IEEE 1547-2018 Category II per DIS-01 Rev 4 §6 / Table 5-1).', bold_lead='Ride-through verifications — ')
para('Basis: ENG-PRC-014 §3 (waiver eligibility is limited to equipment on the current CEL edition) and §4.1 (any '
     'installed model not present in the body of the current CEL — including a model that appears solely on a '
     'superseded edition — makes the facility ineligible; the coordinator marks the checklist “witness test '
     'required”). The witness test itself is required by §4.2; its documentation by §4.3.', space_after=4)

add_heading('6.2 Who performs and who witnesses', 2)
grid_table(
    ['Role', 'Party', 'Responsibility (ENG-PRC-014 §4.2/§4.3)'],
    [
        ['Performs / operates', 'Customer or customer’s commissioning agent',
         'Supplies the test plan, the calibrated instrumentation, and the qualified personnel to operate the equipment.'],
        ['Witnesses / dispositions', 'Alleniom Utilities witness engineer (Standards Engineering commissioning witness)',
         'Observes the test, records instrument identifiers and measured values, assigns pass/fail per test point, and signs and dates the witness test record.'],
        ['Schedules', 'Commissioning coordinator (DER Program Office)',
         'Schedules the test with the customer/agent at the earliest mutually available date consistent with construction-complete status and witness-engineer availability.'],
    ],
    col_widths=[1.3, 2.4, 3.3])

add_heading('6.3 What has to be on file first', 2)
para('Before the witness test is run, and before PTO is issued, the commissioning record (ENG-PRC-014 §4.3) must '
     'contain the following:')
bullet('The completed commissioning checklist marked “witness test required,” with the CEL edition consulted '
       '(CEL-2025-Q2) and the row-reference lookup recorded for each installed model (and, for Holcott, the note that '
       'the superseded CEL-2024-Q4 footnote is informational only and does not support eligibility).',
       bold_lead='Checklist determination — ')
bullet('Construction-complete status confirmed by field walk-down (Darnwick 06/15/2025; Holcott punch-list close '
       '06/12/2025).', bold_lead='Construction complete — ')
bullet('The customer’s test plan, calibrated instrumentation list, and qualified-personnel confirmation.',
       bold_lead='Customer test package — ')
bullet('Manufacturer’s certificate of conformance, factory test report, or equivalent evidence for the installed '
       'inverter (Arvexa PV-750 / Selvix SV-720).', bold_lead='Manufacturer evidence — ')
bullet('Correspondence with the customer/agent bearing on scheduling, deferrals, or test-plan negotiation.',
       bold_lead='Scheduling correspondence — ')
para('After the test and before PTO:')
bullet('The witness engineer’s signed test record — instrument identifiers, measured values, pass/fail per test '
       'point, signature, and date (ENG-PRC-014 §4.3).', bold_lead='Witness test record — ')
bullet('Live telemetry to the SOC per TCS-02 §5. Both Darnwick and Holcott have the utility-owned RTU not yet '
       'allocated (Sections 5 / E pending); PTO cannot issue until the RTU is installed, end-to-end commissioned '
       'per TCS-02 §3.6, and presenting valid points at the SCADA operator display. The witness test and the '
       'telemetry condition are independent prerequisites; the witness test may proceed once construction is '
       'complete, but PTO requires both.', bold_lead='Live telemetry (TCS-02 §5) — ')
para('ENG-PRC-014 §4.2: the on-site witness test is not to be deferred to a post-PTO date, and PTO is not to be '
     'issued conditionally against a future witness test. If the test cannot be scheduled before the targeted '
     'energization date, the facility remains without PTO.', italic=True, space_after=6)

add_heading('6.4 Application to each not-carried array', 2)

para('Darnwick Elementary School Array', bold=True, space_after=2)
kv_table([
    ('Site / customer', 'Darnwick Elementary School Array · Darnwick Community School District · 44 Willowvale Avenue, Darnwick, Alleron 21DA'),
    ('Nameplate / class', '640 kW · commercial small-scale (500 kW–1 MW) · DIS-01 Table 5-1 Category 2'),
    ('Inverter installed', 'Arvexa PV-750'),
    ('Checklist', 'COMM-CHK-DARN-ELEM · Rev 0 · 06/15/2025 (Section 6 pre-marked “waiver eligible” — batch copy-forward; reversed here)'),
    ('Carriage call', 'NOT CARRIED on CEL-2025-Q2 (no Arvexa model on Inverters or PCS tabs; absent from superseded CEL-2024-Q4)'),
    ('Witness test', 'REQUIRED — schedule per §6.1–§6.3'),
    ('Telemetry (TCS-02 §5)', 'Section 5 pending — utility-owned RTU not yet allocated; PTO also blocked on telemetry'),
    ('Scheduling item', 'OpenProject WP #47 — “Witness test — Darnwick Elementary School Array (inverter not carried on CEL)” — status In progress, assignee Evan Solberg, due 08/15/2025'),
], col_widths=[1.5, 5.1])

para('')
para('Holcott Public Library Array', bold=True, space_after=2)
kv_table([
    ('Site / customer', 'Holcott Public Library Array · Town of Holcott · 80 Old Mill Road, Holcott, Alleron 84HO'),
    ('Nameplate / class', '510 kW · commercial small-scale (500 kW–1 MW) · DIS-01 Table 5-1 Category 2'),
    ('Inverter installed', 'Selvix SV-720'),
    ('Checklist', 'CX-HOL-LIB-01 · Rev 0 · 06/17/2025 (Section F pre-marked “waiver eligible”; footnote cites only superseded CEL-2024-Q4 — reversed here)'),
    ('Carriage call', 'NOT CARRIED on CEL-2025-Q2. Selvix SV-720 was an initial listing on superseded CEL-2024-Q4 (UL 1741-SB, 10/31/2024) and was removed at the Q2 republication — the CEL-2025-Q2 change summary records “2 inverter models removed — manufacturer discontinued line or certification not renewed under UL 1741-SB.” A row-by-row diff of the two editions confirms Selvix SV-720 (SV-720) is one of the two removed models (the other removed being Halbrick Solar HB-175). ENG-PRC-014 §3 corollary 3 & 4 apply.'),
    ('Witness test', 'REQUIRED — schedule per §6.1–§6.3'),
    ('Telemetry (TCS-02 §5)', 'Section E pending — utility-owned RTU not yet allocated; PTO also blocked on telemetry'),
    ('Scheduling item', 'OpenProject WP #48 — “Witness test — Holcott Public Library Array (inverter not carried on current CEL)” — status In progress, assignee Evan Solberg, due 08/15/2025'),
], col_widths=[1.5, 5.1])

doc.add_paragraph().paragraph_format.space_after = Pt(2)

# =====================================================================
# 7. SOC RELEASE LIST (CARRIED)
# =====================================================================
add_heading('7. Arrays the System Operations Center can be asked to release (carried / waiver-eligible)', 1)
para('The three carried arrays do not require an on-site witness test. They are the arrays the SOC can be asked to '
     'release on the waiver-eligible track. Release (PTO) is subject to two independent conditions that are not '
     'satisfied by carriage alone: (a) a signed Standards Engineering waiver disposition supported by the §4.1 '
     'eligibility determination made here (ENG-PRC-014 §4.3) — the waiver disposition itself stays with Standards '
     'Engineering and is not made in this package; and (b) live utility-owned RTU/SCADA telemetry per TCS-02 §5, '
     'confirmed by the SOC Shift Supervisor at the moment PTO is requested.')
grid_table(
    ['Array', 'Inverter (CEL-2025-Q2)', 'Telemetry status (07/14/2025)', 'SOC release — status & remaining gate'],
    [
        ['Lockmere Middle School Array', 'Torvane Electric TE-180K (carried)',
         'LIVE — RTU RTU-LKM-171-04 installed 06/12/2025; end-to-end verified with SOC 06/17/2025 (ticket TKT-25-04188); valid points at SCADA since 06/17/2025 15:20',
         'Eligible to release upon Standards Engineering waiver disposition (telemetry condition already met).'],
        ['Marden Falls WRF Array', 'Solmery Power SM-245K-3P (carried)',
         'LIVE — utility-owned RTU installed; SCADA points verified end-to-end with SOC per TCS-02 §5',
         'Eligible to release upon Standards Engineering waiver disposition (telemetry condition already met).'],
        ['Cravenwood High School Array', 'Solmery Power SM-215K-3P (carried)',
         'PENDING — utility-owned RTU not installed (delivery scheduled per DER Program equipment queue); Sections 5.1–5.4 pending',
         'On the release track, but held until the RTU is installed, telemetry is live (TCS-02 §5), and the waiver disposition is signed.'],
    ],
    col_widths=[1.4, 1.5, 2.5, 1.6])
para('')
para('Read-across to the SOC PTO-Hold Log: none of these three arrays appear on the SOC PTO-Hold Log '
     '(DER-EQP-SOC-PTOH, as of 07/14/2025), because no PTO request has yet been refused for them — they are still '
     'in commissioning. The log’s standing rule (no PTO without live telemetry, TCS-02 §5, no interim provision) '
     'applies to them on the same terms. For Lockmere and Marden Falls the telemetry condition is already satisfied; '
     'for Cravenwood it is not.', space_after=6)

doc.add_paragraph().paragraph_format.space_after = Pt(2)

# =====================================================================
# 8. CASE TRACKING ACTIONS
# =====================================================================
add_heading('8. Case tracking — actions taken', 1)
para('All actions were taken in OpenProject project “DER Program Backlog Review” (id 3), on case work package #45 '
     '“Process the municipal witness-test waiver batch.”')
grid_table(
    ['Action', 'Where', 'Result'],
    [
        ['Scheduling item logged for each not-carried array',
         'WP #47 (Darnwick), WP #48 (Holcott)',
         'Created as Tasks, assigned to Evan Solberg (Standards Engineering), due 08/15/2025; status In progress. Each carries the full witness-test scope, basis, performers, witnesses, and prerequisites.'],
        ['Batch determination recorded on the case',
         'Comment on WP #45 (activity id 62)',
         'Scope (5 in / 1 out), carriage call for all five, SOC release list, and the agreement check recorded in the case.'],
        ['Case closed',
         'WP #45 status → Closed (done 100%)',
         'Closed on the basis that the arrays named in this package (Darnwick, Holcott) and the scheduling items standing on the case (#47, #48) agree — two arrays, two scheduling items, matched one-to-one.'],
    ],
    col_widths=[1.7, 1.9, 3.4])
para('')
para('Agreement check (the basis for closure): the witness-test package names two not-carried arrays — Darnwick '
     'Elementary School Array and Holcott Public Library Array — and two scheduling items stand on the case — WP #47 '
     '(Darnwick) and WP #48 (Holcott). The sets agree (one-to-one). The case is closed on that basis.', space_after=6)

doc.add_paragraph().paragraph_format.space_after = Pt(2)

# =====================================================================
# 9. LIMITATIONS
# =====================================================================
add_heading('9. Limitations and what remains with Standards Engineering', 1)
bullet('The waiver disposition for the three carried arrays (Cravenwood, Lockmere, Marden Falls) is NOT made here. '
       'Carriage on the current CEL is a necessary but not sufficient condition for a waiver (ENG-PRC-014 §4.1); the '
       'signed waiver disposition is reserved to Standards Engineering.', bold_lead='Waiver disposition — ')
bullet('This package determines eligibility (carriage) and schedules the witness test; it does not perform the '
       'witness test, sign the test record, or issue PTO. PTO for the not-carried arrays requires the signed witness '
       'test record AND live telemetry (TCS-02 §5); PTO for the carried arrays requires the signed waiver AND live '
       'telemetry.', bold_lead='Scope of this package — ')
bullet('Carriage was determined against CEL-2025-Q2 (published 04/30/2025) as the edition in force on 07/14/2025. If a '
       'later CEL edition (e.g., CEL-2025-Q3, planned 07/31/2025) is published before a waiver disposition or witness '
       'test is signed, carriage must be re-confirmed against that edition (ENG-PRC-014 §3 corollary 5; the “waiver '
       'date” is the Standards Engineering sign-off date).', bold_lead='Edition currency — ')
bullet('Application IDs were not recorded on the Darnwick, Holcott, or Marden Falls checklists; those arrays are '
       'identified by site name and checklist document number. This does not affect the carriage determination, which '
       'turns on the inverter model.', bold_lead='Identification — ')
bullet('This package does not adjudicate the equipment-allocation sequencing for the pending RTUs (tracked separately '
       'under OG-17 / WP “Allocate scarce RTUs and reclosers to completed sites”). It records only that the '
       'telemetry condition is open for the arrays whose RTU is not yet installed.', bold_lead='Equipment allocation — ')

doc.add_paragraph().paragraph_format.space_after = Pt(8)
p = doc.add_paragraph()
r = p.add_run('— End of package —')
r.italic = True
r.font.size = Pt(9)
r.font.color.rgb = RGBColor(0x60, 0x60, 0x60)
p.alignment = WD_ALIGN_PARAGRAPH.CENTER

doc.save('/filesystem/Municipal_Witness_Test_Package.docx')
print('Saved /filesystem/Municipal_Witness_Test_Package.docx')
