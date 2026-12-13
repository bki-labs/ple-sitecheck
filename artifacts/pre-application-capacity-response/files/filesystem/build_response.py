#!/usr/bin/env python3
"""Build the ALN-108 pre-application response Word document."""
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

doc = Document()

# ---- base styles ----
style = doc.styles['Normal']
style.font.name = 'Calibri'
style.font.size = Pt(11)
style.paragraph_format.space_after = Pt(6)
style.paragraph_format.line_spacing = 1.08

def set_cell_shading(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill)
    tcPr.append(shd)

def add_heading(text, level=1):
    h = doc.add_heading(text, level=level)
    for r in h.runs:
        r.font.color.rgb = RGBColor(0x1F, 0x3B, 0x57)
    return h

def para(text, bold=False, italic=False, after=6, before=0, align=None, size=None):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold = bold
    r.italic = italic
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.space_before = Pt(before)
    if align:
        p.alignment = align
    if size:
        r.font.size = Pt(size)
    return p

def bullet(text, bold_lead=None):
    p = doc.add_paragraph(style='List Bullet')
    if bold_lead:
        r = p.add_run(bold_lead)
        r.bold = True
        p.add_run(text)
    else:
        p.add_run(text)
    return p

# ============================================================
# LETTERHEAD
# ============================================================
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run('ALLENION UTILITIES')
r.bold = True; r.font.size = Pt(16); r.font.color.rgb = RGBColor(0x1F,0x3B,0x57)
p.paragraph_format.space_after = Pt(0)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run('DER Program Office  ·  Distribution Planning')
r.bold = True; r.font.size = Pt(12)
p.paragraph_format.space_after = Pt(0)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run('4200 Veldmere Boulevard, Halston, Alleron 01HA  ·  der.program@alleniom.com  ·  (612) 555-0100')
r.font.size = Pt(9.5)
p.paragraph_format.space_after = Pt(2)

# horizontal rule
pPr = p._p.get_or_add_pPr()
pbdr = OxmlElement('w:pBdr')
bottom = OxmlElement('w:bottom')
bottom.set(qn('w:val'),'single'); bottom.set(qn('w:sz'),'8'); bottom.set(qn('w:space'),'1'); bottom.set(qn('w:color'),'1F3B57')
pbdr.append(bottom); pPr.append(pbdr)

doc.add_paragraph().paragraph_format.space_after = Pt(2)

# ============================================================
# ADDRESS BLOCK
# ============================================================
para('July 14, 2025', after=8)

para('Mr. Peter Ashford', after=0)
para('Director of Project Development', after=0)
para('Northline Renewables LLC', after=0)
para('1840 Ferngate Parkway, Suite 210, Halston, Alleron 02HA', after=8)

p = doc.add_paragraph()
r = p.add_run('Via: '); r.bold = True
p.add_run('peter.ashford@northlinerenewables.com  ·  (612) 555-1826')
p.paragraph_format.space_after = Pt(8)

# Subject
p = doc.add_paragraph()
r = p.add_run('Re:  '); r.bold = True
r2 = p.add_run('Response to Pre-Application Request — Written Confirmation of Available Capacity on Feeder ALN-108 for a 3 MW Pure-Generation Project (request dated July 2, 2025)')
r2.bold = True
p.paragraph_format.space_after = Pt(8)

p = doc.add_paragraph()
r = p.add_run('Program case:  '); r.bold = True
p.add_run('DER Program Backlog Review — Work Package #44, "Respond to the Feeder ALN-108 pre-application request" (OpenProject; due 08/15/2025)')
p.paragraph_format.space_after = Pt(10)

para('Dear Mr. Ashford:', after=8)

# ============================================================
# OPENING
# ============================================================
para('The DER Program Office acknowledges receipt of Northline Renewables LLC\u2019s pre-application request dated '
     'July 2, 2025, seeking written confirmation of available capacity on Feeder ALN-108 (Elderpine substation '
     'service area, 13.2 kV) for a 3 MW, pure-generation, export-only photovoltaic project, and requesting any '
     'known conditions or upgrade indications and the scheduling of a pre-application dialogue. This letter is '
     'the Program Office\u2019s written response, prepared against the published Hosting Capacity Map and the '
     'DER Program records as they stand on July 14, 2025.')

# ============================================================
# 1. SUMMARY OF THE CALL
# ============================================================
add_heading('1.  Summary of the determination', level=1)

para('The figure you cite from the published Feeder Hosting Capacity Map (HCM-2024-Q2, published 05/15/2024) '
     '\u2014 3.0 MW of available capacity on Feeder ALN-108 \u2014 does not remain current as of the date of this '
     'response. After adjusting the published value for interconnection queue entries added to Feeder ALN-108 '
     'since that map\u2019s publication, the working interim available capacity on the feeder is 0.8 MW.')

p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(4)
r = p.add_run('Call:  '); r.bold = True
r2 = p.add_run('The Program Office cannot confirm that 3.0 MW of capacity is available for your project. '
               'Your requested 3.0 MW exceeds the working available figure of 0.8 MW by 2.2 MW.')
r2.bold = True; r2.font.color.rgb = RGBColor(0xB0,0x00,0x00)
p.paragraph_format.space_after = Pt(8)

para('The basis for each determination is set out in Sections 2 through 4 below; the conditions and upgrade '
     'indications, the pre-application dialogue steps, and the hosting-capacity map maintenance the request '
     'implies are addressed in Sections 5 through 7; the governing documents, assumptions, and limitations '
     'are recorded in Section 8; and the case-tracking disposition is recorded in Section 9.')

# ============================================================
# 2. DETERMINATION 1
# ============================================================
add_heading('2.  Determination 1 \u2014 The published 3.0 MW figure does not remain current', level=1)

para('Determination. The 3.0 MW published available capacity for Feeder ALN-108 on HCM-2024-Q2 (published '
     '05/15/2024) is not current as of the date of your request (07/02/2025) or the date of this response '
     '(07/14/2025). Distribution Planning\u2019s interim update to the map for this feeder \u2014 the Feeder '
     'ALN-108 Planning Study (Doc no. PLN-ALN-108-2024-10, Rev 1, dated 10/15/2024) \u2014 had already reduced '
     'the working figure to 1.8 MW, and a further queue addition has since occurred.', after=4)

para('Basis relied on.', bold=True, after=2)
bullet('states that the published values \u201cdo not reflect interconnection queue activity recorded after '
       'the publication date,\u201d that \u201cthe active-queue register maintained by the DER Program Office '
       'is the record of that activity,\u201d and that \u201ca pre-application capacity response is prepared '
       'against the published value as adjusted for queue entries added since publication.\u201d A capacity '
       'figure from the published map therefore cannot be communicated externally as current without that '
       'adjustment.', bold_lead='Hosting Capacity Map front matter (HCM-2024-Q2, Applicability note) ')
bullet('records that, as of 10/15/2024, a single post-publication queue entry had been added to Feeder '
       'ALN-108 \u2014 a 1.2 MW project queued on 09/18/2024 (which the Active Queue Report identifies as '
       'PXA-2024-0231, Grantwyck Solar LLC) \u2014 and that the published 3.0 MW less that entry yields an '
       'interim working figure of 1.8 MW. The study expressly states that it '
       '\u201cshould be reissued or superseded if any further queue activity on Feeder ALN-108 arises before '
       'the next quarterly map refresh.\u201d Further queue activity has since arisen (see Determination 2).',
       bold_lead='Feeder ALN-108 Planning Study (PLN-ALN-108-2024-10, dated 10/15/2024) ')
bullet('governs this response: \u201cBefore any capacity figure from the published hosting-capacity map is '
       'communicated externally, confirm that the figure reflects the current state of the affected feeder.\u201d '
       'That confirmation is the purpose of this letter.', bold_lead='Regulatory Affairs Tasking Memo (RA-2025-07-01, dated 07/01/2025, \u00a73.7) ')

# ============================================================
# 3. DETERMINATION 2
# ============================================================
add_heading('3.  Determination 2 \u2014 Working interim available capacity is 0.8 MW', level=1)

para('Determination. Adjusting the published 3.0 MW figure for the post-publication queue entries added to '
     'Feeder ALN-108, the working interim available capacity as of 07/14/2025 is 0.8 MW, calculated as a '
     'straight-line nameplate netting against the published available capacity, which is the method applied '
     'in the 10/15/2024 planning study.')

para('Basis relied on \u2014 queue entries on Feeder ALN-108 (Active Queue Report as of 07/14/2025).', bold=True, after=2)

# Table of ALN-108 entries
tbl = doc.add_table(rows=1, cols=6)
tbl.style = 'Light Grid Accent 1'
tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
hdr = tbl.rows[0].cells
heads = ['Project ID','Customer / Site','Capacity','Queue date','Status','Treatment in this response']
for i,h in enumerate(heads):
    hdr[i].text = h
    for r in hdr[i].paragraphs[0].runs: r.bold = True
    set_cell_shading(hdr[i], '1F3B57')
    for r in hdr[i].paragraphs[0].runs: r.font.color.rgb = RGBColor(0xFF,0xFF,0xFF); r.font.size = Pt(9)

rows = [
    ('PXA-2023-0894','Ravenford Data Services \u2014 Ravenford Campus Rooftop PV','1.1 MW','11/20/2023','ISA executed',
     'Pre-publication; reflected in the published 3.0 MW baseline \u2014 not netted.'),
    ('PXA-2024-0091','Fenwyn Industries Corp \u2014 Fenwyn Facility 3 Array','0.69 MW','04/03/2024','construction',
     'Pre-publication; reflected in the published 3.0 MW baseline \u2014 not netted.'),
    ('PXA-2024-0231','Grantwyck Solar LLC \u2014 Grantwyck ALN-108 Field Solar','1.2 MW','09/18/2024','system impact study',
     'Post-publication; pure generation. Netted in the 10/15/2024 planning study (interim 1.8 MW).'),
    ('PXA-2025-0044','Cindermere Renewables LLC \u2014 Cindermere Feeder Site A','1.0 MW','02/06/2025','technical screening',
     'Post-publication; added after the 10/15/2024 planning study. Netted here.'),
]
for row in rows:
    cells = tbl.add_row().cells
    for i,v in enumerate(row):
        cells[i].text = v
        for r in cells[i].paragraphs[0].runs: r.font.size = Pt(9)

para('', after=2)
para('The two ALN-108 entries queued before the 05/15/2024 publication date \u2014 PXA-2023-0894 (1.1 MW, '
     'queued 11/20/2023) and PXA-2024-0091 (0.69 MW, queued 04/03/2024) \u2014 are identified from the Active '
     'Queue Report by queue date; they are not netted here, consistent with the 10/15/2024 planning study '
     'methodology, which nets only post-publication queue entries against the published value and treats the '
     'published 3.0 MW baseline (described in the study and in the HCM-2024-Q2 basis note as incorporating '
     'existing interconnected DER of record at the time of the underlying study) as already accounting for '
     'pre-publication activity. That study identified a single post-publication queue addition between the '
     '05/15/2024 publication date and 10/15/2024 \u2014 the 1.2 MW project queued 09/18/2024 (PXA-2024-0231) '
     '\u2014 and stated the interim figure as 3.0 \u2212 1.2 = 1.8 MW. The Active Queue Report as of 07/14/2025 '
     'shows one additional post-publication entry \u2014 PXA-2025-0044 (Cindermere Renewables, 1.0 MW, queued '
     '02/06/2025, now in technical screening) \u2014 which post-dates the planning study and was not reflected '
     'in its 1.8 MW figure. No ALN-108 entry appears on the On-Hold Queue Report (07/14/2025), the Abnormality '
     'Hold List, or the Standards Conflict Hold List; no ALN-108 withdrawal appears on the Withdrawal Notice '
     'Log (07/14/2025). Both post-publication entries are therefore active and are netted.')

para('Calculation.', bold=True, after=2)
calc = doc.add_table(rows=1, cols=2)
calc.style = 'Light List Accent 1'
calc.rows[0].cells[0].text = 'Item'
calc.rows[0].cells[1].text = 'Value'
for c in calc.rows[0].cells:
    for r in c.paragraphs[0].runs: r.bold=True
calc_rows = [
    ('Published available capacity \u2014 HCM-2024-Q2, Feeder ALN-108 (05/15/2024)', '3.0 MW'),
    ('Less: PXA-2024-0231, Grantwyck Solar (pure generation, queued 09/18/2024)', '\u2212 1.2 MW'),
    ('Interim working figure per planning study PLN-ALN-108-2024-10 (10/15/2024)', '1.8 MW'),
    ('Less: PXA-2025-0044, Cindermere Renewables (queued 02/06/2025, after the planning study)', '\u2212 1.0 MW'),
    ('Working interim available capacity as of 07/14/2025', '0.8 MW'),
]
for row in calc_rows:
    cells = calc.add_row().cells
    cells[0].text = row[0]; cells[1].text = row[1]
    if row[0].startswith('Working interim') or row[0].startswith('Published') or row[0].startswith('Interim working'):
        for r in cells[0].paragraphs[0].runs: r.bold=True
        for r in cells[1].paragraphs[0].runs: r.bold=True
para('', after=2)
para('Both post-publication queue entries pre-date your request (the Cindermere entry was queued 02/06/2025; '
     'the Grantwyck entry 09/18/2024), so the working figure was already 0.8 MW on the date of your request, '
     'not only on the date of this response.', italic=True, size=10)

# ============================================================
# 4. DETERMINATION 3
# ============================================================
add_heading('4.  Determination 3 \u2014 The 3.0 MW request exceeds available capacity (the call)', level=1)

p = doc.add_paragraph()
r = p.add_run('Determination.  '); r.bold = True
p.add_run('The requested 3.0 MW nameplate AC exceeds the working interim available capacity of 0.8 MW by '
          '2.2 MW. The Program Office therefore cannot confirm 3.0 MW of available capacity on Feeder ALN-108 '
          'for a pure-generation interconnection. ')
r2 = p.add_run('The call, one way or the other, is: not available at 3.0 MW.')
r2.bold = True; r2.font.color.rgb = RGBColor(0xB0,0x00,0x00)
p.paragraph_format.space_after = Pt(6)

para('Basis relied on.', bold=True, after=2)
bullet('the published 3.0 MW value adjusted for post-publication queue entries (1.2 MW + 1.0 MW) '
       'yields 0.8 MW of working available capacity, against which the requested 3.0 MW is measured.',
       bold_lead='Calculation above \u2014 ')
bullet('0.8 MW is a working interim figure produced by straight-line nameplate netting; it is not a '
       'substitute for a full feeder re-study and does not supersede the published 3.0 MW value of record '
       'on the map itself, which remains 3.0 MW until the next map republication. A formal application at '
       '3.0 MW would exceed the working figure and would require a full feeder-level planning study under '
       'the standard Alleniom Distribution Planning methodology before any capacity could be confirmed.',
       bold_lead='Limitation of the figure \u2014 ')

# ============================================================
# 5. CONDITIONS
# ============================================================
add_heading('5.  Conditions, restrictions, and upgrade indications (your request, item 2)', level=1)
bullet('Feeder ALN-108 is a pure-generation feeder segment at 13.2 kV in the Elderpine substation service '
       'area, consistent with the DER category of your proposed project (HCM-2024-Q2).')
bullet('The 0.8 MW working figure is a nameplate netting reference only. A full feeder-level planning study '
       'is required for any consequential project on the feeder; such a study may yield a different available '
       'capacity depending on updated load recordings, revised existing-DER accounting, and re-run thermal, '
       'voltage, and protection screens (PLN-ALN-108-2024-10, \u00a74).')
bullet('The two post-publication queue entries ahead of yours \u2014 Grantwyck (1.2 MW, in system impact study) '
       'and Cindermere (1.0 MW, in technical screening) \u2014 are at the application/queue stage. Should either '
       'be withdrawn or change capacity following study or agreement negotiation, the working figure would '
       'require corresponding adjustment; conversely, any further queue addition would reduce it further.')
bullet('No ALN-108 project is currently on a program hold (on-hold, abnormality, or standards-conflict), and '
       'no ALN-108 withdrawal is recorded, so no capacity restoration is pending.')
bullet('Project sizing guidance: at the working figure, a 3.0 MW project cannot be accommodated on the '
       'feeder as scoped. Northline may wish to re-size to the available headroom, await the next Hosting '
       'Capacity Map refresh / a completed feeder re-study, or identify an alternate point of interconnection.')

# ============================================================
# 6. PRE-APPLICATION DIALOGUE
# ============================================================
add_heading('6.  Pre-application dialogue steps (your request, item 3)', level=1)
para('The Program Office will convene a pre-application dialogue meeting with Distribution Planning and the '
     'DER Program Office. To schedule, please reply to der.program@alleniom.com with two or three preferred '
     'dates. At that meeting Distribution Planning will (i) walk through the basis of the 0.8 MW working '
     'figure, (ii) discuss the feeder re-study timing described in Section 7, and (iii) review the '
     'information and studies that a formal application at your intended or a re-sized capacity would '
     'trigger under the DER Interconnection Standard (DIS-01) and the filed interconnection tariff. Filing a '
     'formal application does not depend on the dialogue; however, the working figure should not be relied '
     'on as a confirmed capacity for project financing decisions.')

# ============================================================
# 7. MAP MAINTENANCE
# ============================================================
add_heading('7.  Hosting-capacity map maintenance this request implies', level=1)
para('This response is logged to flag two map-maintenance items for Distribution Planning:')
bullet('the published map value for ALN-108 (3.0 MW) is stale relative to the queue; the interim planning '
       'study (PLN-ALN-108-2024-10) should be reissued or superseded to carry the additional 1.0 MW '
       'Cindermere entry and the resulting 0.8 MW working figure, on the study\u2019s own instruction that it '
       'be reissued if further queue activity arises.', bold_lead='Reissue of the interim study \u2014 ')
bullet('a refreshed feeder-level planning study for ALN-108 should be scheduled ahead of the next quarterly '
       'map refresh, under the refresh-prioritization criteria in the map front matter (application date, '
       'capacity requested relative to published headroom, and DER category \u2014 pure generation weighted '
       'more heavily). This is also the action required by RA-2025-07-01 \u00a73.7 and is logged as a '
       'follow-up on the case.', bold_lead='Priority feeder re-study \u2014 ')

# ============================================================
# 8. BASIS OF RESPONSE
# ============================================================
add_heading('8.  Basis of response \u2014 governing documents, inputs, assumptions, limitations', level=1)

para('Governing documents (in order of reliance).', bold=True, after=2)
govern = [
    ('Pre-Application Request \u2014 Northline Renewables LLC', '07/02/2025', 'The request being answered; 3 MW pure generation on Feeder ALN-108, citing HCM-2024-Q2 3.0 MW.'),
    ('Feeder Hosting Capacity Map (HCM-2024-Q2, Rev 1)', '05/15/2024', 'Published 3.0 MW available capacity for ALN-108 (Elderpine, 13.2 kV, pure generation, last study 04/2024). Applicability note governs the post-publication adjustment.'),
    ('Feeder ALN-108 Planning Study (PLN-ALN-108-2024-10, Rev 1)', '10/15/2024', 'Interim update; nets the 1.2 MW Grantwyck entry to 1.8 MW; states reissue-on-further-activity instruction and straight-line netting method.'),
    ('Regulatory Affairs Tasking Memo (RA-2025-07-01, Rev 1)', '07/01/2025', '\u00a73.7 Hosting-capacity corrections: confirm the figure reflects the current state of the affected feeder before external communication, and request a priority refresh from Distribution Planning under the published refresh-prioritization criteria; 08/15/2025 League response and 09/10/2025 APUC briefing deadlines.'),
    ('Active Queue Report (ICQ export)', '07/14/2025', 'Source of post-publication queue entries on ALN-108 (PXA-2024-0231, PXA-2025-0044) and of pre-publication entries (PXA-2023-0894, PXA-2024-0091).'),
    ('On-Hold Queue Report; Abnormality Hold List; Standards Conflict Hold List; Withdrawal Notice Log', '07/14/2025', 'Confirm no ALN-108 project is on hold and no ALN-108 withdrawal has restored capacity.'),
    ('Existing-DER Register Extract (ICS-REG-EXT)', '07/14/2025', 'Shows no in-service ALN-108 DER above the 500 kW reporting floor as of 07/14/2025 and excludes in-queue applications (Note 5); in-service DER accounting in the 3.0 MW baseline is per the planning study / HCM basis note, not this register.'),
    ('DER Program Backlog Review \u2014 Work Package #44 (OpenProject)', 'case opened 07/02/2025', 'The Program Office case tracking this request.'),
]
gt = doc.add_table(rows=1, cols=3)
gt.style = 'Light Grid Accent 1'
for i,h in enumerate(['Document','Date','Role in this response']):
    gt.rows[0].cells[i].text = h
    for r in gt.rows[0].cells[i].paragraphs[0].runs: r.bold=True; r.font.size=Pt(9)
    set_cell_shading(gt.rows[0].cells[i],'1F3B57')
    for r in gt.rows[0].cells[i].paragraphs[0].runs: r.font.color.rgb=RGBColor(0xFF,0xFF,0xFF)
for g in govern:
    cells = gt.add_row().cells
    for i,v in enumerate(g):
        cells[i].text = v
        for r in cells[i].paragraphs[0].runs: r.font.size = Pt(9)

para('', after=4)
para('Inputs used.', bold=True, after=2)
bullet('Published available capacity, Feeder ALN-108: 3.0 MW (HCM-2024-Q2).')
bullet('Post-publication queue entries netted: PXA-2024-0231 = 1.2 MW; PXA-2025-0044 = 1.0 MW. Total = 2.2 MW.')
bullet('Working interim available capacity: 3.0 \u2212 2.2 = 0.8 MW.')
bullet('Requested capacity: 3.0 MW AC (pure generation, export-only).')

para('Assumptions.', bold=True, after=2)
bullet('Pre-publication ALN-108 entries (PXA-2023-0894, PXA-2024-0091) are treated as already reflected in '
       'the published 3.0 MW baseline and are not netted, per the 10/15/2024 planning study methodology (which '
       'nets only post-publication entries) and the HCM-2024-Q2 basis note (baseline incorporates existing '
       'interconnected DER of record); the entries are identified as pre-publication from the Active Queue '
       'Report by queue date (both queued before 05/15/2024).')
bullet('Post-publication queue entries are netted by straight-line nameplate against the published value, '
       'the method the planning study applies; the applicability note does not distinguish by processing stage '
       'or by net-metering vs. pure-generation category for the adjustment.')

para('Limitations.', bold=True, after=2)
bullet('The 0.8 MW figure is a working interim reference, not a substitute for a full feeder re-study, and '
       'does not supersede the published 3.0 MW value of record on the map.')
bullet('The figure reflects the queue state as of 07/14/2025 only; any subsequent ALN-108 queue addition, '
       'withdrawal, or capacity change would require reassessment.')
bullet('This response addresses pre-application capacity confirmation only; it is not an interconnection '
       'approval, a study result, or a reservation of capacity, and confers no queue position.')

# ============================================================
# 9. CASE TRACKING RECORD
# ============================================================
add_heading('9.  Case tracking record (Program Office case tracking)', level=1)
para('The request is tracked on the DER Program Backlog Review project as Work Package #44, \u201cRespond to '
     'the Feeder ALN-108 pre-application request\u201d (assignee: June Halloway, Distribution Planning; due '
     '08/15/2025, aligned to the League response). The disposition recorded on the case is as follows.')

ct = doc.add_table(rows=1, cols=2)
ct.style = 'Light Grid Accent 1'
for i,h in enumerate(['Case-tracking entry','Record']):
    ct.rows[0].cells[i].text = h
    for r in ct.rows[0].cells[i].paragraphs[0].runs: r.bold=True
    set_cell_shading(ct.rows[0].cells[i],'1F3B57')
    for r in ct.rows[0].cells[i].paragraphs[0].runs: r.font.color.rgb=RGBColor(0xFF,0xFF,0xFF)
ct_rows = [
    ('Case','WP #44 \u2014 DER Program Backlog Review (OpenProject, project id 3)'),
    ('Subject','Respond to the Feeder ALN-108 pre-application request'),
    ('Request date','07/02/2025'),
    ('Records date','07/14/2025'),
    ('Call recorded on the case',
     'NOT AVAILABLE at 3.0 MW. Working interim available capacity on Feeder ALN-108 = 0.8 MW '
     '(3.0 MW published \u2212 1.2 MW Grantwyck \u2212 1.0 MW Cindermere). Requested 3.0 MW exceeds available by 2.2 MW.'),
    ('Basis recorded on the case',
     'HCM-2024-Q2 Applicability note; PLN-ALN-108-2024-10 (10/15/2024); Active Queue Report 07/14/2025; '
     'RA-2025-07-01 \u00a73.7. No ALN-108 on-hold or withdrawal affects the figure.'),
    ('Follow-up logged on the case',
     '(1) Request a priority feeder-level re-study of ALN-108 from Distribution Planning and reissue/supersede '
     'PLN-ALN-108-2024-10 to carry the 1.0 MW Cindermere entry and the 0.8 MW working figure '
     '(RA-2025-07-01 \u00a73.7; map refresh-prioritization criteria). (2) Schedule the pre-application dialogue '
     'meeting with Distribution Planning and the DER Program Office on Northline\u2019s reply. (3) On any '
     'formal Northline application, run the full feeder-level planning study; treat the 0.8 MW figure as '
     'interim and non-binding on a filed application.'),
    ('Status set on the case','Closed (done ratio 100%). The pre-application capacity question is answered on the record.'),
]
for row in ct_rows:
    cells = ct.add_row().cells
    cells[0].text = row[0]; cells[1].text = row[1]
    for r in cells[0].paragraphs[0].runs: r.bold=True; r.font.size=Pt(9.5)
    for r in cells[1].paragraphs[0].runs: r.font.size=Pt(9.5)

# ============================================================
# CLOSING
# ============================================================
para('', after=6)
para('The DER Program Office appreciates Northline\u2019s early engagement on Feeder ALN-108 and the care '
     'taken to scope the project to the published figure. We regret that the published figure no longer '
     'reflects the feeder\u2019s current state, and we are committed to giving you a current, defensible '
     'number through the re-study described above. Please direct any questions or meeting proposals to '
     'der.program@alleniom.com.', after=10)

para('Respectfully,', after=10)
para('June Halloway', after=0, bold=True)
para('Distribution Planning Engineer', after=0)
para('Alleniom Utilities \u2014 Distribution Planning', after=0)
para('On behalf of the DER Program Office', after=0)
para('june.halloway@alleniom.com  \u00b7  (612) 555-0105', after=0, size=10)

para('', after=6)
para('cc:  DER Program Office (der.program@alleniom.com); Meera Vellanki, Manager, Interconnection Studies; '
     'Ivo Grantham, Manager, DER Planning Group; Harriet Ngoyi, Director, Regulatory Affairs.', size=10, italic=True)

doc.save('/filesystem/ALN-108_PreApplication_Response.docx')
print('Saved /filesystem/ALN-108_PreApplication_Response.docx')
