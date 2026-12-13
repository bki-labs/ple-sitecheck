#!/usr/bin/env python3
"""Build the spillway assessment memo to Callaway."""
from docx import Document
from docx.shared import Pt, Inches, RGBColor, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

def hr(paragraph, color='808080', sz='6'):
    """Add a bottom border (horizontal rule) to a paragraph instead of underscore characters."""
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = OxmlElement('w:pBdr')
    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'), 'single')
    bottom.set(qn('w:sz'), sz)
    bottom.set(qn('w:space'), '1')
    bottom.set(qn('w:color'), color)
    pBdr.append(bottom)
    pPr.append(pBdr)

doc = Document()

# ---- base styles ----
st = doc.styles['Normal']
st.font.name = 'Calibri'
st.font.size = Pt(10.5)
st.paragraph_format.space_after = Pt(6)
st.paragraph_format.line_spacing = 1.08

def H(text, size=12, bold=True, space_before=10, space_after=4, color=None):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    r = p.add_run(text)
    r.bold = bold; r.font.size = Pt(size)
    if color: r.font.color.rgb = RGBColor(*color)
    return p

def P(text, bold=False, italic=False, after=6, before=0, size=10.5):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.space_before = Pt(before)
    r = p.add_run(text)
    r.bold = bold; r.italic = italic; r.font.size = Pt(size)
    return p

def B(text):
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run(text)
    r.font.size = Pt(10.5)
    return p

def N(text):
    p = doc.add_paragraph(style='List Number')
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run(text)
    r.font.size = Pt(10.5)
    return p

# ============ LETTERHEAD ============
p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(0)
r = p.add_run('SUNDIAL ENGINEERING & SURVEY')
r.bold = True; r.font.size = Pt(13)
p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(0)
r = p.add_run('4720 South Rainbow Boulevard, Suite 210  ·  Las Vegas, Nevada 89103  ·  (702) 555-0142  ·  NV COA No. C-3874')
r.font.size = Pt(8.5)
# divider (horizontal rule via border, not underscores)
p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(6); hr(p)

# ============ MEMO HEADER ============
H('MEMORANDUM', size=14, space_before=2, space_after=6)
hdr = doc.add_table(rows=5, cols=2)
hdr.allow_autofit = True
rows = [
    ('TO:', 'Garrett Nokes, Vice President — Land Development, Callaway Land Partners'),
    ('FROM:', 'Max Braddock, Project Manager — Sundial Engineering & Survey'),
    ('DATE:', 'October 31, 2026'),
    ('PROJECT:', 'Desert Sage Ranch — Phase 3 (Job No. 2201-03); IP-26-100288 / FM-26-100290 / TM-22-500041'),
    ('RE:', 'Emergency spillway on Sheet C-9 — engineering assessment to direct the drainage lead\u2019s response to Clark County Public Works comment G-4 (first-round letter dated 10/09/2026)'),
]
for i,(a,b) in enumerate(rows):
    c0 = hdr.cell(i,0).paragraphs[0]; rr=c0.add_run(a); rr.bold=True; rr.font.size=Pt(10)
    c1 = hdr.cell(i,1).paragraphs[0]; rr=c1.add_run(b); rr.font.size=Pt(10)
    hdr.cell(i,0).width=Inches(1.1); hdr.cell(i,1).width=Inches(5.9)
p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(6); hr(p)

# ============ 1. PURPOSE & DISPOSITIONS ============
H('1.  Purpose and dispositions')
P('You asked whether the emergency spillway shown on Sheet C-9 of the Phase 3 improvement plans can be defended as drawn before the drainage lead is assigned to answer Public Works comment G-4, and whether the work triggers an amendment to the Regional Flood Control District\u2013accepted master drainage study. I worked the hydraulics against the improvement plans, the internal QA/QC checklist, the accepted master drainage study, the Phase 3 hydrology and storm-drain worksheets, the preliminary detention worksheet, the Phase 2 comments, and the District acceptance letter. My dispositions, each committed to a single answer, are:')

disp = doc.add_table(rows=1, cols=2); disp.style='Table Grid'; disp.alignment=WD_TABLE_ALIGNMENT.CENTER
hc = disp.rows[0].cells
hc[0].paragraphs[0].add_run('Question').bold=True
hc[1].paragraphs[0].add_run('Disposition').bold=True
disps = [
 ('Does the spillway as drawn on C-9 hold up?',
  'No. The spillway crest (2,858.50 ft) is only 0.70 ft below the top of berm (2,859.20 ft); the CCRFCD minimum freeboard is 1.0 ft, so the spillway cannot pass any flow with 1.0 ft of freeboard, and its capacity at the top of berm (\u2248 35 cfs) leaves no margin against the 100-yr peak inflow (88.4 cfs). The detail also misstates the crest freeboard as 0.71 ft (actual 0.59 ft).'),
 ('Can G-4 be answered with what is on C-9 today?',
  'No. The sheet carries a spillway section and an apron callout, but no sizing calculations, an internally inconsistent freeboard figure, and a hydraulically inadequate geometry. The drainage lead must redesign and re-detail, not merely annotate.'),
 ('Do the revisions trigger an amendment to the accepted master study?',
  'No \u2014 provided the crest stays at 2,858.50 ft, the design storage stays at 6.4 acre-feet, and the 78 cfs outfall cap is unchanged. The fix is to raise the berm for freeboard; that does not change the accepted routing, allocation, or cap. The preliminary detention worksheet (65% impervious / 8.1 acre-feet) must NOT be used as the sizing basis.'),
 ('What must the spillway detail and basin notes show on the revised C-9?',
  'Raise the top of berm to \u2248 2,860.80 ft; add the broad-crested-weir sizing and the storm-exceeding-100-yr routing; correct the freeboard to 0.59 ft; extend the apron to reach natural grade (2,853.00 ft) with a riprap sizing and toe/exit condition; add the basin summary block (G-3).'),
 ('Where does the overflow end up once it leaves the berm?',
  'The spillway is on the east berm; per the C-9 detail the overflow spreads to an open swale in Common-Area Parcel \u201cE\u201d and exits at the Windmill Lane gutter line \u2014 a public street, not the accepted CCRFCD regional outfall. That path must be resolved on the revision.'),
]
for q,a in disps:
    row = disp.add_row().cells
    row[0].paragraphs[0].add_run(q).font.size=Pt(9.5)
    row[1].paragraphs[0].add_run(a).font.size=Pt(9.5)
disp.columns[0].width=Inches(2.4); disp.columns[1].width=Inches(4.5)
for row in disp.rows:
    row.cells[0].width=Inches(2.4); row.cells[1].width=Inches(4.5)

# ============ 2. GOVERNING DOCUMENTS ============
H('2.  Governing documents')
P('In order of authority for this assessment:')
B('CCRFCD Master Drainage Study acceptance letter, 02/28/2022 (FCD_MDS_Acceptance_Letter.pdf) \u2014 accepts the study as the master planning document; fixes the Phase 3 allocation and the outfall cap; defines the amendment triggers.')
B('Master Drainage Study, Desert Sage Ranch, Revision 1, February 2022 (DSR_Master_Drainage_Study.pdf) \u2014 Table 4-1 (6.4 acre-feet, 40.0 acres, 42% impervious); App. C-2 (Phase 3 routed peak inflow 88.4 cfs); App. D-1 (88.4 cfs in / 27.9 cfs out / 6.4 acre-feet); App. D-2 (stage\u2013storage\u2013discharge: 100-yr WSEL 2,857.91 ft; spillway crest 2,858.50 ft at 41.5 cfs; top of berm 2,859.20 ft at 8.02 acre-feet; tailwater 2,857.91 ft).')
B('Improvement Plans, Sheets C-1 through C-9, first submittal 08/21/2026 (DSR_Ph3_Improvement_Plans_C1-C9.pdf) \u2014 C-6 basin plan and C-9 details/sections/weir/basin notes carry the spillway geometry and elevations reviewed here.')
B('CC-PW first-round comment letter, 10/09/2026 (CC-PW_1stReview_Comments_10092026.pdf) \u2014 comment G-4 (Dale Yeoman, PE), plus G-3 (basin summary block).')
B('CC-PW Phase 2 comments, 09/28/2022 and 12/14/2022 (CC-PW_Ph2_Comments_1st_2nd.pdf) \u2014 Phase 2 G-3 required 1.0 ft minimum freeboard, dimensioned, at each basin; resolved. This is the precedent freeboard standard carried into Phase 3.')
B('Phase 3 Hydrology Worksheet, 07/2026 (DSR_Ph3_Hydrology_Worksheet.xlsx) \u2014 sub-basins 3A\u20133D (40.0 acres, 42% impervious); combined Phase 3 peak inflow 88.4 cfs.')
B('Phase 3 Storm Drain HGL Worksheet, 07/2026 (DSR_Ph3_StormDrain_HGL.xlsx) \u2014 S-15 tailwater 2,857.91 ft; basin freeboard 1.29 ft.')
B('Phase 3 Detention Calc, PRELIMINARY internal file, 09/25/2026 (DSR_Ph3_Detention_Calc_prelim.xlsx) \u2014 65% impervious, 2.42 in, 66.5 acres (40.0 + 26.5 offsite), 8.1 acre-feet; does NOT match the accepted study.')
B('Phase 3 QA/QC Checklist, 08/18/2026 (DSR_Ph3_QAQC_Checklist.xlsx) \u2014 item 27 checked the spillway detail as \u201cpresent; crest matches basin section\u201d but did not verify freeboard adequacy or sizing.')
B('Phase 3 Pre-Application Meeting Notes, 06/22/2026 (DSR_Ph3_PreApp_Meeting_Notes.docx) \u2014 Dale Yeoman confirmed no fresh hydrology submittal to RFCD is required so long as Phase 3 matches the volumes and outfall configuration of the accepted study; plan check will verify basin geometry against the study.')
P('Where the preliminary detention worksheet conflicts with the accepted master study, the accepted study governs (it is the CCRFCD-accepted document of record; the worksheet is marked \u201cPRELIMINARY \u2014 internal working file\u201d).')

# ============ 3. DOES THE SPILLWAY HOLD UP ============
H('3.  Does the spillway as drawn on C-9 hold up?  \u2014  No.')
P('The design storm itself is fine. Under the 100-year, 24-hour storm the basin routes to the 100-year water-surface elevation (WSEL) of 2,857.91 ft with 6.4 acre-feet in storage and 27.9 cfs released, all through the primary outlet (Master Drainage Study, App. D-1 and D-2; C-9 storage summary table). The spillway crest at 2,858.50 ft sits 0.59 ft above that WSEL, so the spillway does not engage in the design storm, and the basin freeboard from the 100-year WSEL to the top of berm is 2,859.20 \u2212 2,857.91 = 1.29 ft, which meets the 1.0 ft CCRFCD minimum (C-9 basin notes; Phase 2 comment G-3 standard). The failure is in the emergency condition \u2014 the condition G-4 is written about.')

H('3.1  Freeboard is inadequate (definitive).', size=11, space_before=6)
P('The spillway crest (2,858.50 ft) is only 0.70 ft below the top of berm (2,859.20 ft) \u2014 both from C-9 and from the master study App. D-2. The CCRFCD minimum freeboard is 1.0 ft (C-9 basin notes; Phase 2 G-3). Even at zero flow, the largest freeboard the spillway channel can ever have is 0.70 ft, already below 1.0 ft. To hold 1.0 ft of freeboard, the water surface in the spillway would have to sit at 2,859.20 \u2212 1.0 = 2,858.20 ft, which is below the crest \u2014 i.e. the spillway cannot flow at all while maintaining 1.0 ft of freeboard. The geometry is too shallow by at least 0.30 ft before any water moves, and the deficiency grows with every cubic foot of emergency flow.')

H('3.2  The freeboard figure on the sheet is wrong and inconsistent.', size=11, space_before=6)
P('The spillway detail on C-9 states the crest is \u201c0.71 ft above 100-year water surface.\u201d The basin notes on the same sheet state \u201c0.60 ft above the 100-year water surface.\u201d The actual difference is 2,858.50 \u2212 2,857.91 = 0.59 ft (master study App. D-2 elevations). The detail\u2019s 0.71 ft is incorrect; the notes\u2019 0.60 ft is a rounding of 0.59 ft. One sheet carries three different values for one dimension. The internal QA/QC checklist (item 27, 08/18/2026) confirmed the crest \u201cmatches the basin section\u201d but did not catch either the arithmetic error or the freeboard shortfall \u2014 a gap in the check.')

H('3.3  Capacity is insufficient for storms exceeding the 100-year.', size=11, space_before=6)
P('The spillway is a 20 ft wide broad-crested weir, 6 ft wide in the direction of flow (C-9 detail). Using the broad-crested-weir relation Q = Cw \u00b7 L \u00b7 H^1.5 with Cw = 3.0 (English units) and the maximum available head to the top of berm, H = 2,859.20 \u2212 2,858.50 = 0.70 ft:')
B('Capacity at the top of berm (zero freeboard): Q = 3.0 \u00d7 20 ft \u00d7 0.70 ft^1.5 = 35.1 cfs.')
B('Capacity at 1.0 ft freeboard: 0 cfs (the head would be \u22120.30 ft, below the crest).')
B('Capacity at 0.5 ft freeboard: Q = 3.0 \u00d7 20 ft \u00d7 0.20 ft^1.5 = 5.4 cfs \u2014 essentially none.')
P('The primary outlet passes 41.5 cfs at the spillway crest (master study App. D-2) and more at higher stages, so the total outflow at the top of berm is on the order of 90\u201396 cfs (primary \u2248 61 cfs by extrapolation of the D-2 rating plus the spillway\u2019s 35 cfs). The Phase 3 routed peak inflow for the 100-year, 6-hour storm is 88.4 cfs (master study App. C-2; Hydrology Worksheet). The basin is therefore at the verge of overtopping for the 100-year peak itself, with zero freeboard, and there is only 8.02 \u2212 7.12 = 0.90 acre-feet of surcharge storage between the crest and the top of berm (C-9 storage table) to absorb anything larger. A storm exceeding the 100-year overtops the berm. The spillway as drawn is not a reliable emergency outlet.')

H('3.4  The apron does not reach natural grade.', size=11, space_before=6)
P('The C-9 detail calls for a 15 ft \u00d7 20 ft grouted rip-rap apron, D50 = 12 in, \u201cextending from weir toe to natural grade beyond the berm at elevation 2,853.00 ft.\u201d The drop from the crest (2,858.50 ft) to natural grade (2,853.00 ft) is 5.50 ft; at the exterior berm slope of 3H:1V (C-6, C-9), the horizontal run from the weir toe to natural grade is 5.50 ft \u00d7 3 = 16.50 ft. The 15 ft apron falls about 1.50 ft short, ending roughly 0.50 ft above natural grade on the berm face \u2014 an unprotected segment that will scour. No riprap sizing calculation, exit velocity, or toe cutoff is shown.')

# ============ 4. CAN G-4 BE ANSWERED WITH WHAT'S ON C-9 ============
H('4.  Can G-4 be answered with what is on C-9 today?  \u2014  No.')
P('G-4 asks for freeboard dimensioning, sizing calculations, a spillway section, and erosion protection consistent with the CCRFCD Hydrologic Criteria and Drainage Design Manual. The sheet as drawn has some of the pieces but not a defensible answer:')
B('Present: a spillway section (Detail 4/C-9), a crest elevation (2,858.50 ft), a weir length (20 ft) and width (6 ft), erosion protection (12 in \u00d7 18 in articulated concrete block over geotextile), a grouted-riprap apron callout (15 ft \u00d7 20 ft, D50 = 12 in), and a basin-freeboard note (1.29 ft).')
B('Missing / wrong: (i) sizing calculations \u2014 the detail says only \u201cdesign overflow discharge (routing check under storm exceeding 100-year, 24-hour input)\u201d with no discharge value, no weir equation, no head, no routing result; (ii) a correct freeboard dimension \u2014 the 0.71 ft in the detail is wrong (0.59 ft actual) and disagrees with the 0.60 ft in the notes; (iii) an adequate freeboard \u2014 0.70 ft is below the 1.0 ft minimum; (iv) an apron that reaches natural grade and a riprap/velocity sizing; (v) a defined, acceptable downstream overflow path.')
P('Because the geometry itself is hydraulically inadequate, the drainage lead cannot satisfy G-4 by annotating what is already plotted. The spillway must be redesigned and re-detailed. I have scoped that redesign in Section 6 so the lead has a single direction.')

# ============ 5. AMENDMENT ============
H('5.  Do the revisions trigger an amendment to the accepted master study?  \u2014  No, with one hard condition.')
P('The District\u2019s acceptance letter (02/28/2022) requires a formal amendment and re-review before construction-plan approval for any change to the detention allocations, the outfall allowance, the tributary-area assumptions, the impervious-cover assumption, the hydrologic methodology, the storage-indication input, the phase boundary, the detention-basin location, or the shared-outfall discharge cap. The fix I am directing does not touch any of those:')
B('The spillway crest stays at 2,858.50 ft \u2014 above the 100-year WSEL (2,857.91 ft) \u2014 so the spillway still does not engage in the design routing. The 100-year, 24-hour routing (6.4 acre-feet, 27.9 cfs out) is unchanged.')
B('The Phase 3 detention allocation (6.4 acre-feet), the tributary area (40.0 acres), the impervious cover (42%), the method (Green-Ampt / storage-indication), and the outfall cap (Q100 \u2264 78 cfs) are all unchanged.')
B('The only change is raising the top of berm to add freeboard \u2014 a structural/freeboard refinement, not a change to the accepted volume, outfall configuration, or routing input. The master study expressly allows a phase basin to be sized to \u201cat least the allocated value\u201d (Section 4.3).')
P('Dale Yeoman confirmed the governing expectation at the 06/22/2026 pre-application meeting: so long as the Phase 3 plans match the volumes and outfall configuration in the District-approved master study, no fresh hydrology submittal to Regional Flood Control is required \u2014 a narrative-level reconciliation suffices, though plan check will verify the basin geometry against the study (Pre-App Meeting Notes, \u00a73.2). Raising the berm for freeboard, with the crest and cap held, meets that test.')

H('5.1  The preliminary detention worksheet must not be the sizing basis.', size=11, space_before=6)
P('The internal preliminary detention worksheet (09/25/2026) departs from the accepted study on every controlling input and must not be used to size the spillway:')
P('   Impervious cover: 65% (worksheet) vs. 42% (accepted study, Table 4-1 / App. B).', after=2)
P('   100-yr, 6-hr rainfall: 2.42 in (worksheet) vs. 2.38 in (accepted study, App. A).', after=2)
P('   Tributary area: 66.5 acres = 40.0 + 26.5 acres offsite (worksheet) vs. 40.0 acres (accepted study; the offsite tributary enters at the north boundary into Phase 1, not Phase 3).', after=2)
P('   Required storage: 8.1 acre-feet (worksheet) vs. 6.4 acre-feet allocated (accepted study).', after=2)
P('   Peak inflow: 32.1 cfs (worksheet routing) vs. 88.4 cfs (accepted study, App. C-2).', after=2)
P('If the spillway were sized on the worksheet\u2019s 8.1 acre-feet / 65% basis, the design would depart from the accepted allocation, outfall allowance, impervious assumption, and storage-indication input \u2014 every one of which the acceptance letter lists as an amendment trigger \u2014 and it would not pass the geometry check Dale described. The spillway sizing must be carried on the accepted master study values (42% impervious, 6.4 acre-feet, 88.4 cfs inflow, 27.9 cfs outflow, crest 2,858.50 ft). The worksheet should be corrected to those values or withdrawn.')

# ============ 6. WHAT THE REVISED C-9 MUST SHOW ============
H('6.  What the spillway detail and basin notes must show on the revised C-9')
P('I am committing the design to one fix: raise the top of berm to provide 1.0 ft of freeboard above the design emergency flow, keep the spillway crest at 2,858.50 ft and the 20 ft weir length, and do not change the primary outlet or the accepted routing. Sizing, on the accepted-study inflow of 88.4 cfs (100-yr, 6-hr) taken with the primary outlet blocked (the conservative CCRFCD check):')
B('Head over the crest to pass 88.4 cfs: H = (88.4 / (3.0 \u00d7 20))^(2/3) = 1.29 ft; water surface = 2,858.50 + 1.29 = 2,859.79 ft.')
B('Required top of berm = 2,859.79 + 1.0 ft freeboard = 2,860.79 ft (\u2248 2,860.80 ft). Raise the berm by 2,860.80 \u2212 2,859.20 = 1.60 ft.')
B('Check: Q = 3.0 \u00d7 20 ft \u00d7 1.29 ft^1.5 = 88.4 cfs with 1.0 ft freeboard. With the primary outlet also flowing, the margin is greater.')
P('Spillway detail (Detail 4/C-9), revised:')
N('Set top of berm at 2,860.80 ft; keep crest at 2,858.50 ft, weir length 20 ft, weir width 6 ft. Dimension the freeboard (1.0 ft) and the head (1.29 ft) on the section.')
N('Add the sizing calculations on the sheet: the broad-crested-weir equation, the design emergency discharge (88.4 cfs), the head and capacity with 1.0 ft freeboard, and the storage-indication routing check for a storm exceeding the 100-year, 24-hour. Cite the CCRFCD Hydrologic Criteria and Drainage Design Manual.')
N('Correct the crest freeboard to 2,858.50 \u2212 2,857.91 = 0.59 ft (delete the 0.71 ft figure).')
N('Extend the apron to reach natural grade (2,853.00 ft): at 3H:1V the run from the weir toe is 16.50 ft, so the apron must be at least 16.50 ft (not 15 ft). Add a riprap sizing for the design velocity (\u2248 9.1 fps at H = 1.29 ft, unit discharge 4.42 cfs/ft), a toe cutoff/key, and an exit condition at natural grade.')
N('Dimension flow depth, velocity, and freeboard on the spillway section.')
P('Basin notes, revised:')
N('Add the basin summary block (this also closes G-3): required allocation 6.4 acre-feet; volume provided 6.4 acre-feet at the 100-year WSEL of 2,857.91 ft; reference \u201cMaster Drainage Study, Desert Sage Ranch, Revision 1, February 2022, accepted by CCRFCD 02/28/2022\u201d by title and date.')
N('State both freeboards: basin freeboard (100-yr WSEL to top of berm) and spillway freeboard (design emergency water surface to top of berm), each \u2265 1.0 ft.')
N('State the emergency spillway design discharge (88.4 cfs), the routing basis (storm exceeding 100-yr, 24-hour), and the CCRFCD manual reference.')
N('State the emergency overflow path and its outfall (see Section 7).')

# ============ 7. WHERE THE OVERFLOW ENDS UP ============
H('7.  Where the overflow ends up once it leaves the berm')
P('The emergency spillway is on the east berm (C-6 plan; C-9 detail). The C-9 detail states the design overflow \u201cspreads to downstream open swale in Common-Area Parcel \u2018E\u2019 and exits at Windmill Ln. gutter line.\u201d Windmill Lane is the south boundary public street (existing 40 ft half right-of-way, C-2). So the emergency overflow ends up in the Windmill Lane gutter \u2014 a public street \u2014 not in the accepted CCRFCD regional outfall, which is the existing 30 in RCP stub at the southwest corner of the parent parcel, invert 2,850.75 ft (C-6; C-9 outlet detail; per Phase 2 as-builts), capped at Q100 \u2264 78 cfs (master study Section 5).')
P('That is two problems in one. First, a detention-basin emergency spillway is not supposed to discharge to a street gutter; the CCRFCD manual expects a defined drainage way to an acceptable outfall, and an uncontrolled release to a public street is a safety and flooding exposure the County will not pass. Second, the emergency overflow bypasses the detention/outfall system and the 78 cfs cap entirely \u2014 it reaches the street instead of the regional facility. The revised C-9 must define an acceptable emergency overflow path: route the overflow down a lined swale in Parcel \u201cE\u201d to a point that ties back to the regional outfall corridor (or to an accepted drainage way), show the swale section, capacity, and outfall on the plan, and confirm the receiving system can take the design emergency discharge. If the east-berm location cannot be made to reach an acceptable outfall, the spillway should be relocated to a berm that can. The drainage lead is to bring the overflow-path layout back to me before detailing.')

# ============ 8. RECOMMENDED ACTION ============
H('8.  Recommended action')
N('Direct the drainage lead to revise C-9 per Section 6 (raise berm to 2,860.80 ft, add sizing/routing, correct freeboard, extend apron) on the accepted master-study basis only \u2014 not the preliminary detention worksheet.')
N('Have the drainage lead resolve the emergency overflow outfall per Section 7 and bring the path layout to me before detailing.')
N('Carry the basin summary block on C-9 to close G-3 and G-4 together (both are C-9 basin items).')
N('Correct or withdraw the preliminary detention worksheet (65% / 8.1 acre-feet basis) so it cannot be mistaken for the design basis.')
N('Re-run the internal QA/QC check on the revised C-9 with the freeboard arithmetic and the spillway capacity explicitly verified (the 08/18/2026 check missed both).')
N('No amendment to the accepted master study and no fresh RFCD hydrology submittal are required, on the conditions in Section 5. This position is consistent with Dale Yeoman\u2019s 06/22/2026 pre-application confirmation.')

# ============ 9. BASIS & LIMITATIONS ============
H('9.  Basis and limitations')
P('All elevations, areas, discharges, and allocations cited are taken from the records listed in Section 2; intermediate values were carried without rounding. The broad-crested-weir coefficient Cw = 3.0 (English units) is a standard value for a compacted-fill broad-crested weir; the drainage lead is to confirm the coefficient and the exact emergency-spillway design criterion against the current CCRFCD Hydrologic Criteria and Drainage Design Manual when the calculation is sealed. The primary-outlet extrapolation above the spillway crest (Section 3.3) is an estimate from the accepted D-2 rating; the definitive finding is the freeboard shortfall (0.70 ft < 1.0 ft), which does not depend on that estimate. The recommended berm raise to 2,860.80 ft is sized on the conservative assumption that the primary outlet is blocked and the spillway alone passes the 100-yr, 6-hr peak (88.4 cfs) with 1.0 ft freeboard; with the primary functioning the freeboard is greater. This memo is an internal engineering assessment to direct the resubmittal; it is not the sealed design. The sealed calculation will be prepared by the drainage lead and reviewed by the Engineer of Record.')

# signature
p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(14)
r = p.add_run('Respectfully,'); r.font.size = Pt(10.5)
p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(18)
r = p.add_run('Max Braddock'); r.bold=True; r.font.size=Pt(11)
p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(0)
r = p.add_run('Project Manager  \u00b7  Sundial Engineering & Survey'); r.font.size=Pt(9.5)
p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(0)
r = p.add_run('NV COA No. C-3874  ·  Job No. 2201-03'); r.font.size=Pt(9.5)

# attachments / cc
p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(10)
r = p.add_run('cc:  Priya Sarwal (Sundial \u2014 drainage)  ·  Jonathan R. Kessler, PE (Engineer of Record)  ·  Project file 2201-03'); r.font.size=Pt(9)
p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(0)
r = p.add_run('Attachments:  none (record documents cited by file name in Section 2)'); r.font.size=Pt(9)

doc.save('/filesystem/Memo_to_Callaway_Spillway_2026-10-31.docx')
print('SAVED /filesystem/Memo_to_Callaway_Spillway_2026-10-31.docx')
print('paragraphs:', len(doc.paragraphs), 'tables:', len(doc.tables))
