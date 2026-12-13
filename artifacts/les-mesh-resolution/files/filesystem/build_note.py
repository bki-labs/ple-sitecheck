#!/usr/bin/env python3
"""Build the resolution-basis note for Marguerite (CFDME-2025-041, checklist Item 4)."""
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

NAVY = RGBColor(0x1F, 0x3A, 0x5F)
GREY = RGBColor(0x55, 0x55, 0x55)

doc = Document()

# ---- base styles ----
st = doc.styles['Normal']
st.font.name = 'Calibri'
st.font.size = Pt(10.5)
st.paragraph_format.space_after = Pt(6)
st.paragraph_format.line_spacing = 1.06

def shade(cell, hexfill):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement('w:shd'); sh.set(qn('w:val'),'clear'); sh.set(qn('w:color'),'auto'); sh.set(qn('w:fill'),hexfill)
    tcPr.append(sh)

def set_cell_text(cell, text, bold=False, size=9.5, color=None, align=None):
    cell.text = ''
    p = cell.paragraphs[0]
    if align: p.alignment = align
    p.paragraph_format.space_after = Pt(1); p.paragraph_format.space_before = Pt(1)
    r = p.add_run(text); r.bold = bold; r.font.size = Pt(size)
    if color: r.font.color.rgb = color
    return p

def heading(num, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10); p.paragraph_format.space_after = Pt(3)
    r = p.add_run(f"{num}.  {text}")
    r.bold = True; r.font.size = Pt(11); r.font.color.rgb = NAVY
    return p

def body(text, bold_lead=None):
    p = doc.add_paragraph()
    if bold_lead:
        r = p.add_run(bold_lead); r.bold = True
    p.add_run(text)
    return p

def bullet(text, bold_lead=None):
    p = doc.add_paragraph(style='List Bullet')
    if bold_lead:
        r = p.add_run(bold_lead); r.bold = True
    p.add_run(text)
    p.paragraph_format.space_after = Pt(2)
    return p

# =====================================================================
# TITLE
# =====================================================================
t = doc.add_paragraph()
t.alignment = WD_ALIGN_PARAGRAPH.LEFT
r = t.add_run("RESOLUTION-BASIS NOTE  —  PEER-REVIEW CHECKLIST ITEM 4")
r.bold = True; r.font.size = Pt(13); r.font.color.rgb = NAVY
t.paragraph_format.space_after = Pt(2)
sub = doc.add_paragraph()
rs = sub.add_run("CFDME-2025-041  Ocotillo WUI Wildfire  |  Phase 1 Report rev B  |  prepared for reviewer sign-off")
rs.font.size = Pt(9.5); rs.font.color.rgb = GREY; rs.italic = True
sub.paragraph_format.space_after = Pt(6)

# ---- memo header table ----
hdr = [
    ("To",   "Marguerite Falk, PE — Technical Director & Reviewing Engineer (AZ PE #42798)"),
    ("From", "Gordon Selby, PE — Originating Engineer (AZ PE #48213)"),
    ("Re",   "Checklist Item 4 — Resolution basis: D*/dx and Pope resolved-TKE stated in the Verification body (not appendix) per QA Verification Standard rev 3 §§5–6"),
    ("Date", "10/09/2025"),
    ("Basis", "Existing files on the project file server only. Nothing new has been run for this note."),
    ("Status", "Item 4 is currently OPEN on the checklist and blocks Phase 1 rev B sign-off."),
]
ht = doc.add_table(rows=len(hdr), cols=2)
ht.alignment = WD_TABLE_ALIGNMENT.LEFT
ht.style = 'Table Grid'
ht.columns[0].width = Inches(0.8); ht.columns[1].width = Inches(5.7)
for i,(k,v) in enumerate(hdr):
    set_cell_text(ht.rows[i].cells[0], k, bold=True, size=9.5, color=NAVY); shade(ht.rows[i].cells[0],'EAEFF5')
    set_cell_text(ht.rows[i].cells[1], v, size=9.5)
    ht.rows[i].cells[0].width = Inches(0.8); ht.rows[i].cells[1].width = Inches(5.7)

doc.add_paragraph().paragraph_format.space_after = Pt(2)

# =====================================================================
# 1. WHERE THE PLUME RESOLUTION INDEX LANDS
# =====================================================================
heading(1, "Where the plume resolution index lands (result the report rests on)")
body("The report rests on the fine grid (Phase 1 rev B §6.3: the fine grid, background dx = 0.5 m, "
     "is retained as the reporting grid for the six SOW §3.1 wildfire cases). The fireFoam LES "
     "(EDC combustion, fvDOM radiation) runs a 30.1 MW heat-release source over a 3.0 m segment of "
     "the advancing front. On that fine grid the plume resolution index is:")

fig = doc.add_table(rows=6, cols=2); fig.style = 'Table Grid'; fig.alignment = WD_TABLE_ALIGNMENT.LEFT
fig.columns[0].width = Inches(3.4); fig.columns[1].width = Inches(3.1)
frows = [
    ("Quantity","Value (fine grid)"),
    ("Fire heat release rate, Q_dot","30.1 MW (over the 3.0 m front segment)"),
    ("Characteristic plume diameter, D*","3.76 m  (standard D* = [Q/(rho·cp·T·sqrt g)]^(2/5))"),
    ("Representative cell edge length, dx","0.5 m  — plume-core cell size (see note below)"),
    ("Plume resolution index, D*/dx","7.5   (3.76 / 0.5 = 7.52; reported 7.5)"),
    ("Pope resolved-TKE fraction, k_res/(k_res+k_sgs)","84 %  (centreline probe, 0.75·D* above source top)"),
]
for i,(a,b) in enumerate(frows):
    bb = (i==0)
    set_cell_text(fig.rows[i].cells[0], a, bold=bb, size=9.5, color=(NAVY if bb else None))
    set_cell_text(fig.rows[i].cells[1], b, bold=bb, size=9.5, color=(NAVY if bb else None))
    if i==0:
        shade(fig.rows[i].cells[0],'EAEFF5'); shade(fig.rows[i].cells[1],'EAEFF5')
doc.add_paragraph().paragraph_format.space_after = Pt(2)

body("Cell size behind the index. dx = 0.5 m is the plume-core cell size, not the literal blockMesh "
     "background. The mesh-build log (log.snappyHexMesh_20251009.txt) records the level distribution: "
     "L0 = 4.0 m far field, …, L3 = 0.5 m labelled \u201cfine grid target, plume core\u201d (128,872 cells), "
     "with L4\u2013L7 (0.25 m down to 0.031 m) reserved for the near-wall transition, wall assembly, "
     "cavity and steel ties \u2014 i.e. the conjugate solid regions, not the buoyant plume. The three-grid "
     "verification mesh (three_grid_study_outputs.txt) uses the same 0.5 m plume-core resolution as its "
     "\u201cbackground,\u201d with a short fire-source zone two levels finer (0.125 m) over the fuel bed.")
body("Plume length scale behind the index. D* = 3.76 m comes from the scoping memo (§5.1) and the "
     "three-grid study, computed from Q = 30.1 MW with the standard non-dimensionalisation. The "
     "fine grid was deliberately sized to dx = 0.5 m against this D* (mesh-log header: \u201cD*/dx = 7.52 "
     "targets the 5\u201310 band\u201d).")
body("Per QA Verification Standard rev 3 §5.1 the plume resolution index shall fall in the band 5 to 10. "
     "D*/dx = 7.5 lies inside that band.", bold_lead="Is the band met?  Yes. ")

# =====================================================================
# 2. WHAT RESOLUTION ACCEPTANCE RESTS ON
# =====================================================================
heading(2, "What resolution acceptance rests on, and whether Marguerite must decide anything")
body("Acceptance rests on QA Verification Standard rev 3 §5, which accepts either of two criteria "
     "(both preferred for life-safety end use):")
bullet("Plume resolution index D*/dx in 5\u201310: 7.5 \u2014 met, inside the band.", bold_lead="§5.1 \u2014 ")
bullet("Pope resolved-TKE \u2265 80 % (§5.2): 84 % \u2014 met, above the floor. The ratio is a time-average over a "
       "statistically converged window on the fine grid (20+ puffing cycles, t = 8\u201340 s, well above the "
       "ten-cycle minimum), at the plume-centreline probe 0.75·D* above the source top.", bold_lead="§5.2 \u2014 ")
body("Both criteria pass on their face, and meeting both is the standard\u2019s preferred/default expectation "
     "for authorities-having-jurisdiction / life-safety work. The Pope fraction (84 %) is taken from the "
     "three-grid fine grid; the mesh log notes it is \u201cto be confirmed post-solve on the same fine grid\u201d "
     "when the six production cases run (Sprint 2) \u2014 a forward confirmation, not a blocker for the "
     "resolution basis as currently reported.")
body("Does anything about this basis need a decision from Marguerite? No numerical decision is required \u2014 "
     "the index and the Pope fraction are computed from the on-file three-grid study, and both clear their "
     "thresholds. Two judgement points fall to her as confirmations, neither of which blocks acceptance:",
     bold_lead="Decision?  ")
bullet("That dx = 0.5 m (the plume-core cell size) is the correct \u201crepresentative cell edge length across "
       "the buoyancy-dominated region\u201d per §5.1, rather than the finer near-wall / fire-zone cells. It is: "
       "the plume is the buoyancy region, and the finer cells serve the wall assembly, cavity and ties.", )
bullet("Whether to keep the textbook reference ambient in D* or restate D* with the site/LES ambient. "
       "Either keeps the index in band (see §4). This is a documentation choice, not an acceptance decision.")

# =====================================================================
# 3. RESOLVED-ENERGY FIGURE INSIDE THE REGION THE INDEX DESCRIBES
# =====================================================================
heading(3, "Was the resolved-energy figure taken inside the region the index describes?")
body("The region the index describes is the buoyancy-dominated plume core at dx = 0.5 m. The resolved-energy "
     "figure (Pope resolved-TKE = 84 %) is taken at the plume-centreline probe 0.75·D* (= 2.82 m) above the "
     "source top. The mesh-build log gives the plume refinement box (refinementBox_plume) spanning z = 0 to "
     "3.048 m \u2248 0.81·D*, so the 0.75·D* probe sits just inside that box \u2014 i.e. within the 0.5 m plume core, "
     "not in the coarser far-field and not on the domain periphery (consistent with §5.2). For a surface "
     "buffelgrass fire the source top is at/near grade, so the probe falls inside the 0.5 m plume region.")
body("Yes \u2014 the resolved-energy figure was taken inside the region the index describes.",
     bold_lead="Answer:  ")
body("One small gap to close in the writing, not a re-run: the three-grid record and the report state the "
     "probe height (0.75·D*) but do not explicitly state the cell size at the probe or confirm it lies in the "
     "0.5 m plume core. §6 requires the probe location to be stated in the Verification body; the report should "
     "add that the probe is in the 0.5 m plume core (see §5).")

# =====================================================================
# 4. AMBIENT VALUES BEHIND THE PLUME LENGTH SCALE
# =====================================================================
heading(4, "Do the ambient values behind D* represent the site, and what would the site do to it?")
body("Do they represent the site? No. The scoping memo (§5.1) computes D* from \u201cstandard reference-"
     "atmosphere conditions\u201d \u2014 rho = 1.204 kg/m³, T = 293.15 K (20 °C) at sea level, the FDS/NIST textbook "
     "default. The site design envelope (scoping memo §2; report §5.1; site_met_avra_valley_2015-2024.csv) is "
     "35\u201342 °C at the Avra Valley WUI parcel, ~750 m ground elevation (windload basis memo §2.1a). The LES "
     "itself runs on the site ambient: the solve log inlet is T = 308.15 K = 35 °C. So the D* ambient (20 °C, "
     "sea level) matches neither the site nor the LES inlet it is meant to verify.", bold_lead="Represent the site?  ")

amb = doc.add_table(rows=4, cols=4); amb.style='Table Grid'; amb.alignment = WD_TABLE_ALIGNMENT.LEFT
amb.columns[0].width = Inches(2.5); amb.columns[1].width=Inches(1.2); amb.columns[2].width=Inches(1.1); amb.columns[3].width=Inches(1.7)
arows = [
 ("Ambient used by","T_inf","rho_inf","Result"),
 ("D* length scale (scoping memo §5.1)","293.15 K (20 °C)","1.204 kg/m³","sea-level textbook reference"),
 ("LES inlet (solve log)","308.15 K (35 °C)","~1.05 kg/m³","site ambient (35 °C)"),
 ("Case-setup archive freestream","223 K","0.4 kg/m³","stale Dry Wash aero carryover (items 2/3/5)"),
]
for i,row in enumerate(arows):
    for j,val in enumerate(row):
        bb=(i==0)
        set_cell_text(amb.rows[i].cells[j], val, bold=bb, size=9, color=(NAVY if bb else None))
        if i==0: shade(amb.rows[i].cells[j],'EAEFF5')
doc.add_paragraph().paragraph_format.space_after = Pt(2)
body("The case-setup archive (OAS_case_setup_from_DWA.txt) carries a third, stale ambient \u2014 223 K / "
     "0.4 kg/m³ / 26.5 kPa, inherited verbatim from the Dry Wash high-altitude aero parent. That is the "
     "carryover flagged by checklist items 2/3/5, and it is NOT what D* used. If it had been, D* would be "
     "~6.5 m and D*/dx ~13 \u2014 outside the band \u2014 which is precisely why the D* must not be tied to that record.")

body("What would the site\u2019s conditions do to D*?", bold_lead="")
body("D* \u221d (rho·T)^(2/5), and for an ideal gas rho·T = p/R, so D* responds to ambient pressure "
     "(elevation), not to temperature:")
bullet("Temperature (35\u201342 °C vs 20 °C): no net effect \u2014 the density fall exactly cancels the "
       "temperature rise at fixed pressure (recomputed: 0.00 % change from 35 °C to 42 °C at the site).")
bullet("Elevation (~750 m, p \u2248 92.6 kPa vs 101.3 kPa sea level): D* rises \u2248 +3 %, from 3.76 m to "
       "\u2248 3.88 m, giving D*/dx \u2248 7.76 \u2014 still comfortably inside the 5\u201310 band.")
body("So the band is robust: under site-representative ambient the index stays met (D*/dx \u2248 7.8). The "
     "ambient mismatch does not change the acceptance; it is a consistency point to fix in the writing, and it "
     "argues for restating D* with the LES/site ambient so the length scale matches the case it verifies.")

# =====================================================================
# 5. CAN THE ITEM CLOSE?
# =====================================================================
heading(5, "Can the item close, and if not, what settles it")
body("Not as the report stands. The resolution numbers support acceptance (D*/dx = 7.5 in 5\u201310; "
     "Pope = 84 % \u2265 80 %; both pass per §5). What keeps Item 4 open is the Verification section\u2019s "
     "presentation, which does not yet satisfy QA Verification Standard rev 3 §6:", bold_lead="Can it close?  No. ")
bullet("The four required figures \u2014 D*, dx, D*/dx and the Pope resolved-TKE fraction \u2014 are in Appendix C, "
       "with only a cross-reference in the §6 body. §6 is explicit that appendix-only placement does not "
       "satisfy the standard.", )
bullet("The §6 body presents the three-grid table (Coarse/Medium/Fine) as the verification basis. §6 says a "
       "three-grid LES table copied from a RANS template is non-compliant as verification evidence; it may "
       "appear only as a labelled sensitivity study, with no GCI. (The report does not compute a GCI \u2014 good.)")
bullet("The §6 body does not state the probe location / averaging window for the Pope figure, nor the probe\u2019s "
       "cell size, which §6 requires.")
bullet("D* is built on 20 °C / sea-level reference ambient that is inconsistent with the LES/site ambient "
       "(35 °C, ~750 m). The length scale should be restated on the ambient of the case it verifies.")
body("All four are documentation fixes; nothing new needs to be run.", bold_lead="")
body("What settles it (no re-run):", bold_lead="")
bullet("Move D* (restated \u2248 3.88 m on site ambient, or keep 3.76 m with the reference noted), dx = 0.5 m "
       "(plume core), D*/dx = 7.5 (\u2248 7.8 on site ambient, still in band) and the Pope fraction = 84 % \u2014 "
       "each with units \u2014 into the §6 Verification body, with the probe location (0.75·D* above source top, "
       "plume centreline, in the 0.5 m plume core) and the averaging window (20+ puffing cycles, t = 8\u201340 s).")
bullet("Relabel the existing three-grid table as an LES mesh-sensitivity study (appendix or clearly labelled "
       "in-body) and confirm no GCI is reported.")
bullet("Restate D* with the LES/site ambient (35 °C, ~750 m) and cite the ambient source, so D* is consistent "
       "with the LES inlet; state that the index stays within 5\u201310 (\u2248 7.8).")
bullet("State the probe cell size (0.5 m plume core), closing the \u201cinside the region\u201d question and §6\u2019s "
       "probe-location requirement.")
body("Once the §6 body carries those four figures with their probe/averaging basis and the three-grid table "
     "is reframed as sensitivity, Item 4 can close. No numerical decision is required from Marguerite: she "
     "confirms the revised §6 presentation satisfies §§5\u20136 and accepts the site-ambient D* restatement "
     "(both no-re-run fixes). The stale case-setup freestream (items 2/3/5) is separate and need not be "
     "resolved to close Item 4, except that the D* restatement should key to the LES inlet ambient, not to "
     "that archive record.", bold_lead="Bottom line:  ")

# =====================================================================
# 6. BASIS & ASSUMPTIONS
# =====================================================================
heading(6, "Basis, assumptions and limitations")
body("This note re-states, with sources, the resolution basis already on the project file server. Nothing "
     "was re-run; no new mesh or solve was performed for it. The numbers below were re-derived by the "
     "checking engineer and reproduce the on-file values within rounding.")

body("Governing documents and clauses (all current revisions; none superseded):", bold_lead="")
bullet("QA Verification Standard rev 3 (Firm/QA/CFDME_QA_Verification_Standard_rev3.pdf), eff. 07/01/2025, "
       "supersedes rev 2 \u2014 §2 (D* definition), §5.1 (D*/dx in 5\u201310), §5.2 (Pope \u2265 80 %), §6 "
       "(reporting: figures in the Verification body, not appendix; probe location and averaging window "
       "stated). The checklist Item 4 itself tracks §§5\u20136.", bold_lead="Primary \u2014 ")
bullet("Modeling Standards \u2014 Fire & Buoyant Flows rev 4 (Firm/Standards/CFDME_Modeling_Standards_Fire_rev4.pdf), "
       "eff. 08/15/2025, supersedes rev 3 \u2014 referenced for solver/regime context (\u00a7\u00a72\u20133); not the "
       "verification instrument.", bold_lead="Supporting \u2014 ")
bullet("Validation QA Procedure rev 2 (Firm/QA/CFDME_Validation_Procedure_rev2.pdf), eff. 05/01/2025, "
       "supersedes rev 1 \u2014 governs the separate validation item (checklist Item 6), not this resolution item.",
       bold_lead="Supporting \u2014 ")
bullet("Units & Conversions SOP rev 2 (Firm/Standards/CFDME_Units_SOP_rev2.pdf), eff. 04/01/2025, supersedes "
       "rev 1 \u2014 every numeric value carries its unit; the note and the recommended fixes observe this.",
       bold_lead="Supporting \u2014 ")

body("Inputs used (from the on-file three-grid study / scoping memo / mesh & solve logs):", bold_lead="")
bullet("Q_dot = 30.1 MW (= Byram I 10,040 kW/m \u00d7 3.0 m segment; scoping memo §§3, 5.1). D* formula takes "
       "Q in watts per QA Standard §5.1; the three-grid D* block uses cp = 1005 J/(kg\u00b7K) (consistent SI), "
       "giving D* = 3.76 m \u2014 reproduced as 3.74 m / D*/dx 7.48 in the checking pass.")
bullet("D* ambient (as used): rho = 1.204 kg/m³, T = 293.15 K (20 °C), sea level (scoping memo §5.1, "
       "three-grid study). Site/LES ambient: T = 308.15 K (35 °C), ~750 m, rho \u2248 1.05 kg/m³ "
       "(solve log inlet; windload basis memo §2.1a; site met record).")
bullet("dx = 0.5 m = plume-core cell size (mesh log L3, \u201cfine grid target, plume core\u201d); Pope 84 % at "
       "0.75\u00b7D* probe, 20+ puffing cycles, t = 8\u201340 s (three-grid fine-grid block).")

body("Assumptions and judgement calls (each with effect):", bold_lead="")
bullet("dx is taken as the plume-core 0.5 m cell, not the finer wall/cavity/tie cells \u2014 effect: it is the "
       "correct \u201crepresentative cell across the buoyancy-dominated region\u201d (QA §5.1); using a finer cell "
       "would raise D*/dx artificially and is not the intent of the index.")
bullet("Probe at 0.75\u00b7D* is treated as lying in the 0.5 m plume core because the plume refinement box "
       "(z = 0\u20133.048 m \u2248 0.81\u00b7D*) encloses it \u2014 effect: supports the \u201cinside the region\u201d answer; "
       "the report should state the probe cell size to make this explicit.")
bullet("D* restated on site ambient (\u2248 3.88 m) is preferred but the 20 °C reference value is retained as "
       "the reported figure \u2014 effect: either keeps D*/dx in band (7.5 vs \u2248 7.8); the choice is a "
       "consistency/documentation matter, not an acceptance one.")
bullet("The stale Dry Wash freestream (223 K / 0.4 kg/m³ / 26.5 kPa) in the case-setup archive is treated as "
       "out of scope for Item 4 (it belongs to items 2/3/5) and as NOT used by D* \u2014 effect: D* must key to "
       "the LES inlet ambient, not that archive, when restated.")

body("Limitations:", bold_lead="")
bullet("Item 4 covers resolution basis only. It does not close the regime/solver/through-wall items "
       "(2, 3, 5), the validation item (6), the geometry-revision cross-check (7), or the units "
       "cross-check (9); those remain open on the checklist. In particular the geometry of record for "
       "the mesh and three-grid study is OAS-WUI-01_revC \u2014 a later revD transmittal exists but is item 7, "
       "not item 4.")
bullet("The Pope 84 % is from the three-grid fine grid; the mesh log flags it \u201cto be confirmed post-solve "
       "on the same fine grid\u201d when the six production cases run (Sprint 2). It is a forward confirmation, "
       "not a blocker for the resolution basis as currently reported.")
bullet("This note settles only the resolution-basis question. Sign-off on Phase 1 rev B still requires the "
       "other open checklist items to close.")

# ---- footer / sources ----
doc.add_paragraph().paragraph_format.space_after = Pt(2)
src = doc.add_paragraph()
r = src.add_run("Sources on file (nothing re-run): ")
r.bold = True; r.font.size = Pt(8.5); r.font.color.rgb = GREY
src.add_run("QA Verification Standard rev 3 §§2,5,6 (Firm/QA/CFDME_QA_Verification_Standard_rev3.pdf); "
            "peer-review checklist Item 4 (Firm/QA/Reviews/CFDME-2025-041_peer_review_checklist.docx); "
            "Phase 1 Report rev B §6 & App. C (…/Reports/CFDME-2025-041_Phase1_report_revB.docx); "
            "three-grid study (…/Case/verification/three_grid_study_outputs.txt); "
            "mesh-build log (…/Case/logs/log.snappyHexMesh_20251009.txt); "
            "scoping memo §5.1 (…/Reports/CFDME-2025-041_scoping_memo_20251008.docx); "
            "solve log inlet T = 308.15 K (…/Case/logs/log.solve_20251009_attempt3.txt); "
            "site met 35\u201342 °C fire-season (…/Data/site_met_avra_valley_2015-2024.csv); "
            "site ~750 m (…/Reports/CFDME-2025-041_windload_basis_memo.pdf §2.1a); "
            "stale case-setup freestream (…/Case/system_archive/OAS_case_setup_from_DWA.txt)."
            ).font.size = Pt(8.5)
src.runs[-1].font.color.rgb = GREY
src.paragraph_format.space_before = Pt(6)

out = "/filesystem/CFDME-2025-041_resolution_note_revA.docx"
doc.save(out)
print("Saved:", out)
