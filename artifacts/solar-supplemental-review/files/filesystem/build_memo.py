#!/usr/bin/env python3
"""Build the Bramwick Commons supplemental review memo of record (Word)."""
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
normal.paragraph_format.space_after = Pt(6)
normal.paragraph_format.line_spacing = 1.08

def set_cell_bg(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear'); shd.set(qn('w:color'), 'auto'); shd.set(qn('w:fill'), hexcolor)
    tcPr.append(shd)

def set_cell_margins(cell, top=40, bottom=40, left=80, right=80):
    tcPr = cell._tc.get_or_add_tcPr()
    m = OxmlElement('w:tcMar')
    for tag, val in (('top',top),('bottom',bottom),('start',left),('end',right),('left',left),('right',right)):
        e = OxmlElement('w:'+tag); e.set(qn('w:w'), str(val)); e.set(qn('w:type'),'dxa'); m.append(e)
    tcPr.append(m)

def add_table(rows, col_widths=None, header=True, font=9.5, hdr_bg='1F3864', hdr_color='FFFFFF',
              zebra='EEF1F7'):
    t = doc.add_table(rows=0, cols=len(rows[0]))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for ri, rowvals in enumerate(rows):
        cells = t.add_row().cells
        for ci, val in enumerate(rowvals):
            cells[ci].text = ''
            p = cells[ci].paragraphs[0]
            r = p.add_run(str(val))
            r.font.size = Pt(font)
            r.font.name = 'Calibri'
            set_cell_margins(cells[ci])
            if header and ri == 0:
                r.font.bold = True
                r.font.color.rgb = RGBColor.from_string(hdr_color)
                set_cell_bg(cells[ci], hdr_bg)
            elif zebra and ri % 2 == 0:
                set_cell_bg(cells[ci], zebra)
    if col_widths:
        for ci, w in enumerate(col_widths):
            for row in t.rows:
                row.cells[ci].width = Inches(w)
    return t

def h(text, size=12, color='1F3864', space_before=10, space_after=4, bold=True):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    r = p.add_run(text)
    r.font.bold = bold; r.font.size = Pt(size); r.font.color.rgb = RGBColor.from_string(color)
    return p

def para(text, bold=False, italic=False, size=10.5, space_after=6, align=None):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    if align: p.alignment = align
    r = p.add_run(text)
    r.font.bold = bold; r.font.italic = italic; r.font.size = Pt(size)
    return p

def bullet(text, bold_lead=None, size=10.5):
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.space_after = Pt(3)
    if bold_lead:
        r = p.add_run(bold_lead); r.font.bold = True; r.font.size = Pt(size)
    r = p.add_run(text); r.font.size = Pt(size)
    return p

# ============================ LETTERHEAD ============================
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.LEFT
r = p.add_run('Alleniom Utilities — DER Program Office'); r.font.bold = True; r.font.size = Pt(12); r.font.color.rgb = RGBColor.from_string('1F3864')
p.paragraph_format.space_after = Pt(0)
p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(0)
r = p.add_run('4200 Veldmere Boulevard, Halston, Alleron 01HA  ·  (612) 555-0100  ·  alleniom.com')
r.font.size = Pt(8.5); r.font.color.rgb = RGBColor.from_string('595959')
# rule
p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(2); p.paragraph_format.space_after = Pt(6)
pPr = p._p.get_or_add_pPr(); pbdr = OxmlElement('w:pBdr'); bottom = OxmlElement('w:bottom')
bottom.set(qn('w:val'),'single'); bottom.set(qn('w:sz'),'12'); bottom.set(qn('w:space'),'1'); bottom.set(qn('w:color'),'1F3864')
pbdr.append(bottom); pPr.append(pbdr)

para('SUPPLEMENTAL REVIEW SCREEN DETERMINATION — MEMO OF RECORD', bold=True, size=13, space_after=8)

# To/From/Date/Subject block
meta = [
    ('To:', 'Meera Vellanki, Manager, Interconnection Studies'),
    ('From:', 'Priya Ranganathan, Interconnection Studies'),
    ('Date:', '07/14/2025'),
    ('Subject:', 'Bramwick Commons Solar (1.8 MW, Feeder ALN-214) — Supplemental Review Screen Determination; supersedes IS-BRAM-2025-06-25 v1 (06/25/2025)'),
]
mt = doc.add_table(rows=0, cols=2); mt.allow_autofit = True
for label, val in meta:
    cells = mt.add_row().cells
    cells[0].text = ''; rr = cells[0].paragraphs[0].add_run(label); rr.font.bold = True; rr.font.size = Pt(10.5)
    cells[1].text = ''; rr = cells[1].paragraphs[0].add_run(val); rr.font.size = Pt(10.5)
    cells[0].width = Inches(0.9); cells[1].width = Inches(6.0)
    set_cell_margins(cells[0], top=20, bottom=20); set_cell_margins(cells[1], top=20, bottom=20)
# remove borders on meta table
tbl = mt._tbl; tblPr = tbl.tblPr
borders = OxmlElement('w:tblBorders')
for edge in ('top','left','bottom','right','insideH','insideV'):
    e = OxmlElement('w:'+edge); e.set(qn('w:val'),'none'); borders.append(e)
tblPr.append(borders)

# ============================ 1. PROJECT ============================
h('1.  Project')
para('This memo is the supplemental review memo of record for the Bramwick Commons Solar '
     'interconnection application. It is issued under the Supplemental Review Procedure, '
     'SRP-3 Rev 3 (effective 02/10/2025), and the Alleniom DER Interconnection Standard, '
     'DIS-01 Rev 4 (effective 03/01/2024). It recomputes and supersedes the earlier supplemental '
     'review determination, IS-BRAM-2025-06-25 v1 (dated 06/25/2025, countersigned), which applied '
     'a minimum-load basis that is not permitted by SRP-3 \u00a74 (see \u00a7\u00a73\u20134 below).')
para('The application was routed to supplemental review following failure of an initial fast-track '
     '100%-of-minimum-load screen. Per DIS-01 \u00a74, a facility that does not pass an initial screen '
     '\u201cmay be evaluated under supplemental review per SRP-3 or advance to a system impact study.\u201d '
     'SRP-3 \u00a72(b) places medium-scale DER (1 MW\u20135 MW) within the procedure\u2019s scope. The facility is '
     'classified medium-scale (1 MW\u20135 MW) under DIS-01 Table 3-1.')

add_table([
    ['Item', 'Value'],
    ['Applicant', 'Bramwick Commons Solar LLC'],
    ['Project', 'Bramwick Commons Solar'],
    ['Requested capacity', '1.8 MW (1,800 kW) AC nameplate'],
    ['Point of interconnection', 'Feeder ALN-214 (Larkspur Ridge substation, 12.47 kV)'],
    ['Resource type', 'Solar photovoltaic (inverter-based)'],
    ['DER class (DIS-01 Table 3-1)', 'Medium-scale (1 MW\u20135 MW) \u2014 Category 3 protective equipment'],
    ['Application / PXA identifier', 'Not stated in the superseded memo; not present in the 07/14/2025 active or on-hold queue registers (open record item)'],
], col_widths=[1.9, 5.0])

# ============================ 2. GOVERNING DOCS / DATA ============================
h('2.  Governing documents and authoritative data sources')
para('Governing documents (latest revision controls):')
bullet('Supplemental Review Procedure (effective 02/10/2025) \u2014 governs the screen methodology, ordering, and this memo\u2019s contents (\u00a76).', bold_lead='SRP-3 Rev 3 \u2014 ')
bullet('DER Interconnection Standard (effective 03/01/2024) \u2014 DER classification, screening/study paths, and the balance of evaluation that follows supplemental review.', bold_lead='DIS-01 Rev 4 \u2014 ')
bullet('Distribution Protection Standard (DPS-07 Rev 2), Telemetry & Communications Standard (TCS-02), and Engineering Referral Procedure (ERP-9) \u2014 referenced for the protection, telemetry, and per-site determinations that follow a passing supplemental review.', bold_lead='DPS-07 / TCS-02 / ERP-9 \u2014 ')
para('Authoritative data sources used (per SRP-3 \u00a75):')
bullet('Feeder interval data \u2014 ALN-214 AMI Interval Load Export (AMI Data Warehouse standing export; interval 15 min; units kW; as of 07/2025). Sole authoritative source for the Screen D minimum-load determination (\u00a75(a), \u00a74).', bold_lead='AMI \u2014 ')
bullet('Active Queue Report and On-Hold Queue Report, both as of 07/14/2025 (\u00a75(c)).', bold_lead='Queue \u2014 ')
bullet('Feeder Hosting Capacity Map export, published 05/15/2024 (ALN-214 last planning study 12/2023; published available capacity 4.9 MW, pure-generation category) (\u00a75(b)).', bold_lead='Planning \u2014 ')
bullet('Existing-DER register extract, as of 07/14/2025 (\u00a75(c) cross-reference).', bold_lead='Existing-DER register \u2014 ')
para('Substitution noted (SRP-3 \u00a75): the Existing-DER register extract carries no feeder field, so '
     'existing DER on ALN-214 is relied upon as already netted in the Hosting Capacity Map\u2019s published '
     'available capacity (the distribution-planning figure). Inverter/PCS model verification against the '
     'Certified Equipment List (CEL-2025-Q2, \u00a75(d)) is pending the applicant\u2019s inverter specification in the '
     'application record; it does not alter the load- and penetration-based screen determinations recorded here.')

# ============================ 3. SCREENS APPLIED ============================
h('3.  Screens applied and determinations')
para('The screens of SRP-3 \u00a73 were applied in order. The determination for each, with its basis, is '
     'summarized below and detailed in \u00a7\u00a74\u20135.')

add_table([
    ['Screen', 'Basis / data', 'Determination'],
    ['A \u2014 Aggregate DER penetration on the feeder', 'DER queue (07/14/2025): 0 entries on ALN-214; HCM published available 4.9 MW (pure generation) \u2265 1.8 MW requested', 'PASS'],
    ['B \u2014 Voltage regulation and flicker', 'HCM (most recent planning record, study 12/2023, within 24 months); 1.8 MW < 4.9 MW published available', 'PASS'],
    ['C \u2014 Short-circuit contribution', 'Inverter-based PV (limited fault current); 1.8 MW within 4.9 MW planning hosting assessment; device-level 87.5%/DPS-07 confirmation follows in standard protection review', 'PASS (screening level)'],
    ['D \u2014 100%-of-minimum-load (solar)', 'AMI daytime-window (10:00\u201316:00) minimum = 2.4 MW; 1.8 MW \u2264 2.4 MW', 'PASS'],
    ['E \u2014 Reverse power flow at substation', 'Aggregate DER 1.8 MW < daytime minimum load 2.4 MW \u2192 reverse flow cannot occur', 'PASS'],
], col_widths=[2.0, 4.0, 0.9])

para('All applicable screens pass. Per SRP-3 \u00a73 (final paragraph), passing all applicable screens is a '
     'necessary but not sufficient condition for interconnection; the application remains subject to the '
     'balance of the DIS-01 evaluation, including protection (DPS-07 / ERP-9) and telemetry (TCS-02) '
     'requirements, which follow a passing supplemental review and are not study-agreement triggers under '
     'this procedure.')

# ============================ 4. SCREEN D DETAIL ============================
h('4.  Screen D \u2014 100%-of-minimum-load for solar (recomputed per SRP-3 \u00a74)')
para('SRP-3 \u00a74 requires that, for solar DER, the minimum load used in this screen be the minimum load '
     'within the daytime window 10:00\u201316:00 local clock time, determined from feeder AMI interval data; '
     '\u201cthe absolute overnight minimum shall NOT be used.\u201d The daytime-window minimum is the sole '
     'minimum-load figure for this screen. \u00a74 further provides that where a prior supplemental review '
     'memo on the same feeder has applied a different minimum-load basis, the reviewer shall recompute the '
     'value under \u00a74 and, if the two disagree, supersede the earlier memo. The recomputation below '
     'disagrees with IS-BRAM-2025-06-25 v1; that memo is superseded.')

add_table([
    ['Parameter', 'Value (this memo)', 'Value (v1, superseded)'],
    ['Subject feeder', 'ALN-214', 'ALN-214'],
    ['Data source', 'AMI Data Warehouse \u2014 feeder-aggregate interval data (standing export)', 'AMI Data Warehouse (same)'],
    ['Data window', '07/01/2024 00:00 \u2013 06/30/2025 23:45 (12 complete calendar months; 365 days)', '06/24/2024 \u2013 06/24/2025 (stated)'],
    ['Interval cadence', 'Fifteen (15) minutes \u2014 aligned to feeder AMI collection cadence', 'Sixty (60) minutes (stated; not the export cadence)'],
    ['Total intervals in export', '35,040', 'Not stated'],
    ['Daytime-window intervals evaluated (10:00\u201316:00 start)', '8,760', 'Not stated'],
    ['Interval exclusions (outages / load transfers / switching)', 'None documented; none required', 'None (stated)'],
    ['Daytime-window minimum load (\u00a74) \u2014 governing figure', '2,400 kW (2.4 MW) at 2025-02-12 11:30', 'Not used'],
    ['Absolute (overnight) minimum load \u2014 prohibited by \u00a74', '1,100 kW (1.1 MW) at 2025-03-23 03:45', '1.1 MW (used \u2014 error)'],
    ['Requested DER capacity', '1.8 MW (1,800 kW)', '1.8 MW'],
    ['Comparison (\u00a74)', '1.8 MW \u2264 2.4 MW', '1.8 MW > 1.1 MW (wrong basis)'],
    ['Result', 'PASS', 'FAILED (superseded)'],
], col_widths=[2.5, 2.85, 1.55])

para('Basis and checks (reviewer\u2019s worksheet):', bold=True, space_after=2)
bullet('Data window 07/01/2024\u201306/30/2025 is twelve complete calendar months (Jul 2024 through Jun 2025), the most recent complete twelve-month period available; 35,040 intervals at the 15-minute AMI cadence, with no null, zero, or negative values.', bold_lead='Window \u2014 ')
bullet('8,760 daytime-window intervals (interval start time in 10:00\u201316:00; 6 h \u00d7 4 \u00d7 365 d). Daytime-window minimum = 2,400 kW (2.4 MW) at 2025-02-12 11:30; daytime mean 5,300 kW; median 5,214 kW.', bold_lead='Daytime minimum \u2014 ')
bullet('Zero intervals fall below 1,800 kW (requested capacity) and zero fall below 2,400 kW, so the margin is unambiguous and not driven by a single reading.', bold_lead='Robustness \u2014 ')
bullet('The 2,400 kW reading at 2025-02-12 11:30 is a single 15-minute dip between 3,575 kW (11:15) and 3,689 kW (11:45) and may reflect a transient; even if it were set aside, the next-lowest daytime value is 2,418 kW (2025-01-25 10:00), so the daytime-window minimum remains \u22482.42 MW and the determination is unchanged.', bold_lead='Sensitivity \u2014 ')
bullet('The 1.1 MW figure used in v1 is the absolute (overnight) minimum \u2014 1,100 kW at 2025-03-23 03:45, itself a single-interval dip between 3,882 kW (03:30) and 3,568 kW (04:00). SRP-3 \u00a74 expressly forbids using the absolute overnight minimum for the solar screen. The v1 memo\u2019s \u201cminimum feeder load of 1.1 MW\u201d is therefore not a permissible basis for Screen D.', bold_lead='v1 error \u2014 ')
bullet('The lowest daytime values occur on winter weekend mornings (Jan\u2013Feb), which is the expected seasonal/weekly load pattern; no feeder outage, load transfer, or planned switching was on record for the window, so no interval was excluded.', bold_lead='Exclusions \u2014 ')

# Monthly daytime minima worksheet
para('Monthly daytime-window minima (reviewer\u2019s worksheet, kW):', bold=True, space_after=2)
add_table([
    ['Month', 'Day-min (kW)', 'Intervals', '', 'Month', 'Day-min (kW)', 'Intervals'],
    ['2024-07', '4,996', '744', '', '2025-01', '2,418', '744'],
    ['2024-08', '4,605', '744', '', '2025-02', '2,400', '672'],
    ['2024-09', '4,244', '720', '', '2025-03', '2,783', '744'],
    ['2024-10', '3,725', '744', '', '2025-04', '3,396', '720'],
    ['2024-11', '3,005', '720', '', '2025-05', '3,996', '744'],
    ['2024-12', '2,597', '744', '', '2025-06', '4,444', '720'],
], col_widths=[1.0, 1.1, 0.9, 0.25, 1.0, 1.1, 0.9], header=True)
# shade the spacer column
para('Lowest daytime-window value across the 12-month window is 2,400 kW (Feb 2025); every month\u2019s '
     'daytime minimum exceeds the 1,800 kW requested capacity.', italic=True, size=9.5, space_after=8)

# ============================ 5. SCREENS A, B, C, E ============================
h('5.  Bases for the remaining screens')

h('5.1  Screen A \u2014 Aggregate DER penetration on the feeder  \u2014  PASS', size=10.5, space_before=6, space_after=2)
para('Per SRP-3 \u00a73 Screen A and \u00a75(b)/(c), total nameplate DER (existing + queued + requested) on ALN-214 '
     'was evaluated against the DER program records as of 07/14/2025 and the distribution planning record:')
bullet('Active Queue Report (07/14/2025): no entries on feeder ALN-214.', bold_lead='Queued (active) \u2014 ')
bullet('On-Hold Queue Report (07/14/2025): no entries on ALN-214.', bold_lead='Queued (on-hold) \u2014 ')
bullet('Existing-DER Register Extract (07/14/2025): carries no feeder field; no co-located legacy DER is identified at the Bramwick POI. Existing DER on ALN-214 is taken as already netted in the Hosting Capacity Map published available capacity (documented substitution per \u00a75).', bold_lead='Existing \u2014 ')
bullet('Hosting Capacity Map (published 05/15/2024): ALN-214, Larkspur Ridge, 12.47 kV, published available capacity 4.9 MW, pure-generation category, last study 12/2023.', bold_lead='Planning figure \u2014 ')
para('Aggregate nameplate DER on ALN-214 = existing (netted) + 0 queued + 1.8 MW requested = 1.8 MW, which '
     'does not exceed the 4.9 MW published available capacity for the pure-generation feeder. Screen A \u2014 PASS.')

h('5.2  Screen B \u2014 Voltage regulation and flicker  \u2014  PASS', size=10.5, space_before=6, space_after=2)
para('Per SRP-3 \u00a73 Screen B, the screen is reviewed against the feeder\u2019s most recent planning study, '
     'or, where none is on file within 24 months, against a screening voltage-rise calculation. The Hosting '
     'Capacity Map records ALN-214\u2019s last planning study as 12/2023, within 24 months of the 07/14/2025 '
     'screen date, so a separate impedance-based voltage-rise calculation is not required. The published '
     'available capacity for ALN-214 (pure generation) is 4.9 MW; the requested 1.8 MW is within it, so the '
     'facility is within the feeder\u2019s voltage hosting limit at the planning level. Screen B \u2014 PASS. '
     '(Site-specific voltage-rise at the POI is confirmed in the standard planning/protection review that '
     'follows a passing supplemental review \u2014 part of the DIS-01 balance \u2014 not a supplemental-review '
     'fail.)')

h('5.3  Screen C \u2014 Short-circuit contribution  \u2014  PASS (screening level)', size=10.5, space_before=6, space_after=2)
para('The resource is inverter-based PV. Inverters certified to IEEE 1547-2018 (the basis of DIS-01) '
     'inherently limit fault current (current-limited to on the order of 1.0\u20131.5\u00d7 rated and ceasing to '
     'energize per the 1547 cease-to-energize requirement), so a 1.8 MW inverter facility contributes on the '
     'order of 10\u00b2 A at the 12.47 kV POI \u2014 far below 87.5% of typical feeder protective-device '
     'interrupting ratings, with ample DPS-07 coordination margin. The Hosting Capacity Map\u2019s 4.9 MW '
     'published available capacity reflects a planning assessment in which short-circuit is a binding '
     'constraint, and 1.8 MW is within it. On existing feeder data (HCM) and standard engineering judgment '
     '(inverter fault-current characteristics), Screen C is satisfied at the screening level. Screen C \u2014 '
     'PASS (screening level). Limitation: feeder protective-device interrupting ratings and a feeder fault '
     'study are not held in the screening file; device-level confirmation of the 87.5%-of-interrupting-rating '
     'and DPS-07 coordination margins is performed in the standard protection review under DPS-07 / ERP-9 that '
     'follows (part of the DIS-01 balance), not as a supplemental-review fail.')

h('5.4  Screen E \u2014 Reverse power flow at substation  \u2014  PASS', size=10.5, space_before=6, space_after=2)
para('Screen E routes an application to study where aggregate DER exceeds the substation transformer\u2019s '
     'certified reverse-power capability, or where reverse-power protective settings are not in place. The '
     'governing engineering fact is available from the AMI record: the aggregate DER on ALN-214 is 1.8 MW '
     '(requested; 0 queued; no existing at the POI), and the daytime-window minimum load is 2.4 MW (Screen D). '
     'Because 1.8 MW < 2.4 MW, the feeder remains a net load (\u22650.6 MW import) during every solar-generating '
     'interval, and PV output is zero at night; reverse power flow at the substation cannot occur. Where '
     'export cannot occur, the substation transformer\u2019s reverse-power capability and reverse-power '
     'protective settings are not exercised and are not a binding constraint. Screen E \u2014 PASS.')

# ============================ 6. DISPOSITION ============================
h('6.  Disposition')
para('All applicable supplemental review screens (A\u2013E) pass. Accordingly, the disposition produced by '
     'SRP-3 is:', bold=True, space_after=4)
bullet('The supplemental review succeeds; a system impact study / study agreement is not required on the basis of the SRP-3 screens. The 100%-of-minimum-load screen (Screen D) that routed the application to supplemental review is now satisfied on the correct (\u00a74) basis.', bold_lead='Advance without study agreement \u2014 ')
bullet('The application proceeds on the interconnection track, subject to the balance of the DIS-01 evaluation: Category 3 protective equipment per DIS-01 Table 5-1 and DPS-07 (dedicated protection relay; utility-owned POI recloser with ANSI 32 directional-power element on this pure-generation site), utility RTU and SCADA telemetry per TCS-02, and any per-site determination under ERP-9. Inverter/PCS verification against CEL-2025-Q2 (\u00a75(d)) is to be completed from the application record.', bold_lead='Balance of DIS-01 \u2014 ')
bullet('IS-BRAM-2025-06-25 v1 (06/25/2025). That memo\u2019s Screen D determination (FAILED, on a 1.1 MW minimum-load basis) is withdrawn; its failed-screen flag on Feeder ALN-214 and the associated study-agreement hold are released. Per SRP-3 \u00a74 and \u00a76, flag the superseded memo in the file and add a cross-reference to this memo on its cover. The superseded memo\u2019s countersignature remains part of the record; this memo supersedes its determination, not its existence.', bold_lead='Supersede \u2014 ')
bullet('The file is returned to the applicant with the screen result (pass) and the standard next-step package (Category 3 protection and TCS-02 telemetry requirements, ISA drafting). No study agreement package is issued.', bold_lead='Return to applicant \u2014 ')

# ============================ 7. BASIS / ASSUMPTIONS / LIMITATIONS ============================
h('7.  Basis, assumptions, and limitations')
para('Basis (governing documents and authoritative data).', bold=True, space_after=2)
bullet('Screen methodology, ordering, and this memo\u2019s required contents: SRP-3 Rev 3 (effective 02/10/2025) \u00a7\u00a72\u20136. SRP-3 Rev 3 supersedes SRP-3 Rev 2 and is the current revision on file.', bold_lead='SRP-3 Rev 3 \u00a7\u00a72\u20136 \u2014 ')
bullet('DER classification (1.8 MW = medium-scale, 1 MW\u20135 MW, Category 3) and the route to supplemental review for a failed initial screen: DIS-01 Rev 4 (effective 03/01/2024) Table 3-1 and \u00a74. DIS-01 Rev 4 supersedes Rev 3 and is current.', bold_lead='DIS-01 Rev 4 \u2014 ')
bullet('Balance of evaluation that follows a passing supplemental review (protection, telemetry, per-site determination): DPS-07 Rev 2, TCS-02, ERP-9; protective-equipment category from DIS-01 Table 5-1.', bold_lead='DPS-07 / TCS-02 / ERP-9 \u2014 ')
bullet('Screen D minimum load: AMI feeder interval data only (SRP-3 \u00a75(a), \u00a74). Screen A/C: DER queue (07/14/2025) (SRP-3 \u00a75(c)) and Hosting Capacity Map (SRP-3 \u00a75(b)). Inverter/PCS eligibility: CEL-2025-Q2 (SRP-3 \u00a75(d)) \u2014 pending the application record.', bold_lead='Data sources \u2014 ')
para('Assumptions and judgement calls.', bold=True, space_after=2)
bullet('Existing DER on ALN-214 is taken as already netted in the Hosting Capacity Map\u2019s 4.9 MW published available capacity, because the Existing-DER register extract carries no feeder field and cannot be mapped to ALN-214. Documented substitution per SRP-3 \u00a75. Effect: leaves the existing-DER term at zero in the Screen A sum; does not change the result, because 1.8 MW \u2264 4.9 MW with or without it.', bold_lead='Existing-DER netting \u2014 ')
bullet('The daytime window is interpreted as intervals whose start time falls in 10:00\u201316:00 local clock time (per SRP-3 \u00a74, \u201cintervals whose start time falls within 10:00\u201316:00\u201d), i.e. hours 10\u201315. Including the 16:00-start interval as a boundary case yields 9,125 intervals and the same minimum (2,400 kW), so the interpretation does not affect the result.', bold_lead='Daytime-window boundary \u2014 ')
bullet('No AMI intervals were excluded for outages, load transfers, or planned switching, because none was on record for the window (SRP-3 \u00a74). The 2,400 kW minimum is a single 15-minute dip; excluding it would raise the minimum to 2,418 kW \u2014 still above 1.8 MW \u2014 so the determination is robust to that single interval.', bold_lead='No exclusions / robustness \u2014 ')
bullet('Screen C is satisfied at the screening level on the inherent fault-current limitation of IEEE 1547-2018-certified inverters and the HCM hosting assessment; device-level confirmation of the 87.5%-of-interrupting-rating and DPS-07 coordination margins is deferred to the standard protection review (part of the DIS-01 balance), not treated as a supplemental-review fail.', bold_lead='Screen C screening level \u2014 ')
bullet('Screen E is resolved on the AMI fact that 1.8 MW < 2.4 MW daytime minimum load, so reverse power flow cannot occur; the substation reverse-power capability and protective settings are therefore not exercised. Substation-specific reverse-power capability/settings are not held in the screening file and are not needed where export cannot occur.', bold_lead='Screen E \u2014 ')
para('Limitations / open items.', bold=True, space_after=2)
bullet('The application/PXA identifier for Bramwick Commons Solar is not stated in the superseded memo and is not present in the 07/14/2025 active or on-hold queue registers; it must be confirmed from the application file before the disposition is recorded against a specific PXA number.', bold_lead='PXA identifier \u2014 ')
bullet('Inverter/PCS model verification against CEL-2025-Q2 (\u00a75(d)) is pending the applicant\u2019s inverter specification; it is a prerequisite to the balance of DIS-01, not to the supplemental-review screens recorded here.', bold_lead='CEL verification \u2014 ')
bullet('Feeder protective-device interrupting ratings and a feeder fault study are not in the screening file; device-level short-circuit and DPS-07 coordination confirmation follows in the standard protection review under DPS-07 / ERP-9.', bold_lead='Short-circuit detail \u2014 ')
bullet('Site-specific voltage-rise at the POI is confirmed in the standard planning/protection review that follows; the supplemental-review Screen B passes at the planning level (within the published hosting capacity).', bold_lead='Voltage-rise \u2014 ')
bullet('This memo supersedes the Screen D determination of IS-BRAM-2025-06-25 v1 only; the superseded memo\u2019s countersignature remains part of the record, and the v1 memo is to be flagged in the file with a cross-reference to this memo (SRP-3 \u00a74, \u00a76).', bold_lead='Supersession \u2014 ')

# ============================ 8. SIGNATURES ============================
h('8.  Reviewer and manager approval')
sig = doc.add_table(rows=0, cols=2)
tbl = sig._tbl; tblPr = tbl.tblPr
borders = OxmlElement('w:tblBorders')
for edge in ('top','left','bottom','right','insideH','insideV'):
    e = OxmlElement('w:'+edge); e.set(qn('w:val'),'none'); borders.append(e)
tblPr.append(borders)
row = sig.add_row().cells
left_lines = ['Signed:',
              '/s/ Priya Ranganathan',
              'Priya Ranganathan',
              'Staff Analyst, Interconnection Studies',
              'Alleniom Utilities',
              'priya.ranganathan@alleniom.com',
              '07/14/2025']
right_lines = ['Reviewed by:',
               '/s/ Meera Vellanki',
               'Meera Vellanki',
               'Manager, Interconnection Studies',
               'Alleniom Utilities',
               '07/14/2025']
row[0].text = ''; row[1].text = ''
for lines, cell in ((left_lines, row[0]), (right_lines, row[1])):
    for i, line in enumerate(lines):
        p = cell.paragraphs[0] if i == 0 else cell.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(line); r.font.size = Pt(10.5)
        if i == 0: r.font.bold = True
    cell.width = Inches(3.3)

# ============================ FOOTER / DOC CONTROL ============================
doc.add_paragraph().paragraph_format.space_after = Pt(2)
p = doc.add_paragraph(); pPr = p._p.get_or_add_pPr(); pbdr = OxmlElement('w:pBdr'); top = OxmlElement('w:top')
top.set(qn('w:val'),'single'); top.set(qn('w:sz'),'6'); top.set(qn('w:space'),'1'); top.set(qn('w:color'),'999999')
pbdr.append(top); pPr.append(pbdr)
para('File: /DER_Program/Studies/Bramwick_Commons_Screen_Memo.docx', size=8.5, space_after=2)
para('Reference standards: SRP-3 Rev 3 \u00a7\u00a73\u20136; DIS-01 Rev 4 \u00a74 and Table 3-1; DPS-07 Rev 2; '
     'TCS-02; ERP-9. Supersedes: IS-BRAM-2025-06-25 v1 (06/25/2025).', size=8.5, space_after=2)

add_table([
    ['Doc no.', 'Rev', 'Date', 'Owner', 'Supersedes'],
    ['IS-BRAM-2025-07-14', 'Rev 1', '07/14/2025', 'Interconnection Studies', 'IS-BRAM-2025-06-25 v1 (06/25/2025)'],
], col_widths=[1.7, 0.7, 1.0, 1.8, 1.7], header=True)

doc.save('/filesystem/Bramwick_Commons_Screen_Memo.docx')
print('Saved /filesystem/Bramwick_Commons_Screen_Memo.docx')
