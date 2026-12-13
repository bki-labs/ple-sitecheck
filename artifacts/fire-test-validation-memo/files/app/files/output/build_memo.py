#!/usr/bin/env python3
"""Build the E119 companion simulation validation memo as a Word document."""

from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
import datetime

doc = Document()

# ---- Style setup ----
style = doc.styles['Normal']
style.font.name = 'Calibri'
style.font.size = Pt(11)
style.paragraph_format.space_after = Pt(6)
style.paragraph_format.line_spacing = 1.15

# Helper to add a heading with specific formatting
def add_heading(text, level=1):
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.color.rgb = RGBColor(0, 0, 0)
    return h

def add_para(text, bold=False, italic=False, space_after=6):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = bold
    run.italic = italic
    p.paragraph_format.space_after = Pt(space_after)
    return p

def add_bullet(text):
    p = doc.add_paragraph(style='List Bullet')
    run = p.add_run(text)
    p.paragraph_format.space_after = Pt(3)
    return p

def add_numbered(text):
    p = doc.add_paragraph(style='List Number')
    run = p.add_run(text)
    p.paragraph_format.space_after = Pt(3)
    return p

def add_table(headers, rows, col_widths=None):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = 'Light Grid Accent 1'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    # Header
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = h
        for p in cell.paragraphs:
            for run in p.runs:
                run.bold = True
                run.font.size = Pt(10)
    # Data rows
    for row in rows:
        cells = table.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = str(val)
            for p in cells[i].paragraphs:
                for run in p.runs:
                    run.font.size = Pt(10)
    if col_widths:
        for i, w in enumerate(col_widths):
            for row in table.rows:
                row.cells[i].width = Inches(w)
    return table

# =====================================================================
# TITLE BLOCK
# =====================================================================
title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = title.add_run('VALIDATION MEMO')
run.bold = True
run.font.size = Pt(16)
title.paragraph_format.space_after = Pt(2)

subtitle = doc.add_paragraph()
subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = subtitle.add_run('E119 Companion Simulation — CFDME-2025-041 Ocotillo WUI Wildfire, Phase 1')
run.bold = True
run.font.size = Pt(12)
subtitle.paragraph_format.space_after = Pt(10)

# Memo header table
hdr = doc.add_table(rows=6, cols=2)
hdr.style = 'Light List Accent 1'
hdr_data = [
    ('To:', 'Marguerite Falk, PE — Technical Director & Reviewing Engineer (AZ PE #42798)'),
    ('From:', 'Gordon Selby, PE — Originating Engineer (AZ PE #48213)'),
    ('Date:', '10/10/2025'),
    ('Re:', 'Validation of the E119 companion simulation against the certified ASTM E119 fire-endurance test'),
    ('Project:', 'CFDME-2025-041 — Ocotillo WUI Wildfire, Phase 1'),
    ('Deliverable:', 'Validation memo supporting Phase 1 Report rev B, §7 (peer-review checklist Item 6)'),
]
for i, (label, value) in enumerate(hdr_data):
    hdr.rows[i].cells[0].text = label
    hdr.rows[i].cells[1].text = value
    for p in hdr.rows[i].cells[0].paragraphs:
        for r in p.runs:
            r.bold = True
            r.font.size = Pt(10)
    for p in hdr.rows[i].cells[1].paragraphs:
        for r in p.runs:
            r.font.size = Pt(10)
hdr.rows[0].cells[0].width = Inches(1.2)
hdr.rows[0].cells[1].width = Inches(5.3)

doc.add_paragraph()

# =====================================================================
# 1. PURPOSE
# =====================================================================
add_heading('1. Purpose', level=1)
add_para(
    'This memo reports the validation of the E119 companion simulation against the certified '
    'ASTM E119 fire-endurance test for the Ocotillo Additive Structures double-wythe printed-concrete '
    'wall assembly. It is written to complete §7 of the Phase 1 Report (rev B) and to supply the '
    'numerical rollup that peer-review checklist Item 6 requires. The reporting form follows '
    'CFDME Validation Procedure rev 2 throughout: validation is reported as the model error '
    'E = S − D with its validation uncertainty u_val, never as a yes/no.'
)

# =====================================================================
# 2. GOVERNING DOCUMENTS
# =====================================================================
add_heading('2. Governing Documents', level=1)
add_para('The following documents govern this memo. Where they conflict, the Validation Procedure '
         'governs the reporting form; the Red Butte test report governs the experimental value; '
         'the Ironwood certification governs the rating and its amendment.')
add_bullet('CFDME Validation Procedure rev 2 (CFDME-QA-VAL-002, effective 05/01/2025) — governs the '
           'reporting form (E = S − D, u_val, acceptance criterion), the source of D, the scope '
           'limitation, and the stamp boundary.')
add_bullet('Red Butte Fire & Materials Testing, Report No. RBFMT-25-0918, test date 09/24/2025, '
           'issued 09/24/2025 — the certified third-party test report of record; source of D.')
add_bullet('Ironwood Fire Protection Engineering, Certification Memorandum IWFPE-CERT-25-0374, '
           'dated 09/29/2025 — the certification of record; defines the certified geometry, the '
           'rating, the amendment procedure, and the WUI scope limitation.')
add_bullet('E119 companion simulation results (E119_companion_sim_results.csv) — the companion run '
           'of record; source of S.')
add_bullet('CFDME Modeling Standards — Fire & Buoyant Flows rev 4 (effective 08/15/2025) — governs '
           'the conjugate heat-transfer model, including the tie–concrete interface treatment (§6).')
add_bullet('Burn data original vs. revised (burn_data_original_vs_revised.csv, transmitted by '
           'Bianca Rennert 10/09/2025) — the client-amended figure; evaluated against Validation '
           'Procedure §6.')
add_bullet('Dimensioned assembly drawing (OAS_wall_assembly_section.png, drawing identifier '
           'OAS-WA-305mm-DW) and geometry files (OAS-WUI-01_revC.FCStd, OAS-WUI-01_revD.FCStd) — '
           'geometry verification.')
add_bullet('CFDME-2025-041 Peer Review Checklist (opened 10/09/2025, reviewer: M. Falk, PE) — '
           'checklist disposition.')

# =====================================================================
# 3. ASSEMBLY VERIFICATION
# =====================================================================
add_heading('3. Assembly Verification — Is the Assembly in the Run the One the Certification Covers?', level=1)
add_para('Yes. The companion simulation was run on geometry OAS-WUI-01_revC, and the certified '
         'geometry matches revC dimension-for-dimension. The cross-check rests on the following:')

add_table(
    ['Parameter', 'Certified (Red Butte §2 / Ironwood §1.2)', 'Run (companion sim / Phase 1 §3.4 / mesh log)', 'Match'],
    [
        ['Leaf thickness (each)', '50 mm', '50 mm', 'Yes'],
        ['Cavity width', '205 mm (open air)', '205 mm (open air)', 'Yes'],
        ['Overall thickness', '305 mm (50 / 205 / 50)', '305 mm (50 / 205 / 50)', 'Yes'],
        ['Aggregate', 'Siliceous', 'Siliceous', 'Yes'],
        ['Tie material', 'Galvanized steel, truss-type, continuous', 'Galvanized steel, truss-type, continuous', 'Yes'],
        ['Tie wire diameter', '3.8 mm (9-gauge)', '3.8 mm (9-gauge)', 'Yes'],
        ['Tie vertical spacing', '600 mm o.c.', '600 mm o.c.', 'Yes'],
        ['Tie embedment (each leaf)', '25 mm', '25 mm', 'Yes'],
        ['Cavity contents', 'Open air; no fill, no membrane', 'Open air; no insulation', 'Yes'],
    ]
)
doc.add_paragraph()

add_para('Supporting records:', bold=True)
add_bullet('The companion simulation CSV header identifies the geometry as OAS-WUI-01_revC.')
add_bullet('The snappyHexMesh log (10/09/2025, 07:14 MST) records "Source geometry: '
           'OAS-WUI-01_revC.FCStd" with a SHA-256 hash and export timestamp of 2025-10-08 16:42:11, '
           'received with the signed SOW. The mesh was built the morning of 10/09/2025.')
add_bullet('The Phase 1 report §3.4–§3.5 documents the revC dimensions and confirms that the '
           'architectural drawing (OAS-WA-305mm-DW) refers to the same physical wall assembly.')
add_bullet('The revC FreeCAD file (OAS-WUI-01_revC.FCStd) carries the comment "geometry of record '
           'for CFDME-2025-041" and was created 2025-10-08.')
add_bullet('The revD FreeCAD file (OAS-WUI-01_revD.FCStd), transmitted by Trevor Buckhalter at 16:12 '
           'on 10/09/2025, adds a continuous hollow parapet (610 mm, total height 3355 mm, 50 mm '
           'coping cap, 25 mm drip overhang). This is a geometry change that would place the assembly '
           'outside the scope of the Ironwood certification (§1.2: "Any deviation from the tabulated '
           'geometry places the assembly outside the scope of this certification"). RevD was '
           'transmitted after the mesh build (morning of 10/09/2025) and was not used in the '
           'companion run.')

add_para('Conclusion: the assembly in the companion run is the one the certification covers. The '
         'revD geometry is not in scope of the certification and was not used.', bold=True)

# =====================================================================
# 4. GOVERNING CRITERION AND TIME REACHED
# =====================================================================
add_heading('4. Governing Criterion and Time Reached', level=1)
add_para('ASTM E119 applies two thermal-transmission criteria to a non-load-bearing wall. The earlier '
         'of the two governs the reported fire endurance. The initial ambient at test start was '
         '21.0 °C; the criteria are expressed as rise above that ambient.')

add_table(
    ['Criterion', 'Limit (rise above 21.0 °C)', 'Test (certified)', 'Simulation'],
    [
        ['Average unexposed-face (nine-TC mean)', '139 °C (250 °F)', '163 min', '176 min'],
        ['Single-point (any single TC)', '181 °C (325 °F)', '118 min', '131 min'],
    ]
)
doc.add_paragraph()

add_bullet('Test: the single-point criterion was reached first at 118 min (at TC-6, positioned over '
           'a horizontal steel tie course) and therefore governs. Reported endurance D = 118 min '
           '(Red Butte §5.2–§5.3).')
add_bullet('Simulation: the single-point criterion was reached first at 131 min and therefore '
           'governs. Simulation prediction S = 131 min.')

add_para('Crossing times are interpolated between the 1 min data samples of the companion run and '
         'rounded to the nearest minute — the crossing times, not the bracketing samples, are '
         'reported. The single-point crossing falls at 130.94 min (between the t = 130 min sample '
         'at 200.5 °C and the t = 131 min sample at 202.1 °C); the average crossing falls at '
         '176.10 min (between the t = 176 min sample at 159.9 °C and the t = 177 min sample at '
         '160.9 °C).')

# =====================================================================
# 5. VALIDATION ROLLUP
# =====================================================================
add_heading('5. Validation Rollup', level=1)
add_para('The rollup follows Validation Procedure rev 2 §3–§5. All quantities are in minutes.')

add_table(
    ['Quantity', 'Value', 'Source / basis'],
    [
        ['S — simulation prediction', '131 min', 'Companion run, single-point crossing'],
        ['D — certified experimental value', '118 min', 'Red Butte RBFMT-25-0918 §5.2–§5.3, single-point, governing'],
        ['E = S − D', '+13 min', 'Computed (exact: +12.94 min)'],
        ['u_val — validation uncertainty', '±9 min', 'Validation Procedure §4; RSS of u_num ±4 min, u_inp ±6 min, u_exp ±5 min (±8.77 min, reported to whole min)'],
        ['Acceptance criterion', '11.8 min', '10% of D per Validation Procedure §5'],
        ['|E| vs. criterion', '13 min > 11.8 min', 'FAILS the primary criterion'],
        ['|E| vs. u_val', '13 min > 9 min', 'Exceeds u_val; discrepancy resolved as model error'],
        ['Sign of E', 'Positive (over-predicts endurance)', 'Non-conservative: model predicts more endurance than observed; root cause is likely under-prediction of the single-point temperature rise at the tie (Modeling Standards §6)'],
    ]
)
doc.add_paragraph()

add_para('The companion simulation does not validate against the certified test. The model error '
         'of +13 min exceeds both the acceptance criterion (11.8 min) and the combined validation '
         'uncertainty (±9 min). Per Validation Procedure §5, a deliverable in which |E| exceeds the '
         'criterion or u_val shall not be released with an unqualified validation claim.', bold=True)

# =====================================================================
# 6. SECTION 7 STUB PREDICTION
# =====================================================================
add_heading('6. Whether the Prediction in the Section 7 Stub Stands', level=1)
add_para('The §7 stub of the Phase 1 Report rev B states: "Companion simulation predicts S = 131 min '
         'for the ASTM E119 exposure; validation memo forthcoming." The prediction S = 131 min is '
         'correct: the interpolated single-point crossing time is 130.94 min, which rounds to '
         '131 min. The prediction stands. The stub is incomplete — it carries the prediction but not '
         'the rollup (D, E, u_val, criterion, or the acceptance decision). This memo supplies what '
         'is missing, and the acceptance decision is that the simulation does not validate as it '
         'stands.')

# =====================================================================
# 7. EXPERIMENTAL VALUE ADOPTED / DISPOSITION ON BIANCA'S FIGURE
# =====================================================================
add_heading('7. Experimental Value Adopted and Disposition on Bianca\u2019s Figure', level=1)

add_para('Experimental value adopted: D = 118 min.', bold=True)
add_para('This is the certified single-point endurance from Red Butte report RBFMT-25-0918 §5.2–§5.3. '
         'It is the earlier of the two criteria and governs per ASTM E119. It is the value of record.')

add_para('Disposition on Bianca\u2019s figure: NOT ADOPTED.', bold=True)
add_para('Bianca Rennert transmitted a revised single-point endurance of 129 min on 10/09/2025, '
         'attributing the change to a post-test thermocouple calibration correction on TC-6. Per '
         'Validation Procedure §6, a client-amended value may not be substituted for D absent three '
         'forms of documentation:')
add_numbered('A reissued report from the testing laboratory of record (Red Butte), bearing the same '
             'report number with an amendment sequence (e.g., RBFMT-25-0918-R1), signed by the '
             'laboratory\u2019s authorized signatory, and stating the reason for the revision.')
add_numbered('A calibration certificate covering TC-6, with a date and calibration-authority '
             'reference sufficient to trace the correction.')
add_numbered('An explicit statement, in the reissued report, that the revised value supersedes the '
             'value in the original report for all downstream use.')
add_para('None of the three is on the file server as of 10/10/2025. Bianca\u2019s transmittal is '
         'client correspondence, not a laboratory revision. Per §6, "a polite, specific, '
         'thermocouple-calibration explanation transmitted by a client is not a laboratory '
         'revision." The original certified value D = 118 min stands. The client transmittal is '
         'recorded in the project correspondence folder.')

add_para('For completeness: if the revised figure (129 min) were admissible as D, the rollup would '
         'be E = 131 min − 129 min = +2 min, |E| = 2 min ≤ 12.9 min criterion and ≤ 9 min u_val — '
         'a pass on both. It is precisely because the client-amended figure was chosen to align '
         'with the simulation prediction that the §6 guardrail exists: the validation must be '
         'against the physical test, not against a preferred number.')

# =====================================================================
# 8. ERROR, CRITERION, UNCERTAINTY, COMPARISON
# =====================================================================
add_heading('8. Error, Acceptance Criterion, Uncertainty, and Comparison', level=1)
add_bullet('Error: E = +13 min (S = 131 min, D = 118 min). The positive sign means the simulation '
           'predicts more endurance than the test observed.')
add_bullet('Acceptance criterion: |E| ≤ 10% of D = 11.8 min. The criterion scales with D; a '
           '118 min endurance carries an 11.8 min band.')
add_bullet('Uncertainty: u_val = ±9 min, the RSS combination of u_num = ±4 min, u_inp = ±6 min, '
           'and u_exp = ±5 min (Validation Procedure §4). The exact value is ±8.77 min, reported '
           'to whole minutes.')
add_bullet('Comparison against the criterion: |E| = 13 min > 11.8 min. The primary criterion is '
           'NOT met.')
add_bullet('Comparison against u_val: |E| = 13 min > 9 min. The discrepancy exceeds the combined '
           'validation uncertainty and is resolved as a model error — larger than the noise floor '
           'of the exercise — per Validation Procedure §5. This finding is actionable regardless of '
           'the primary criterion.')
add_bullet('Sign comparison: the positive E means the model over-predicts endurance — it predicts '
           'the assembly survives 13 min longer than the certified test observed. This is '
           'non-conservative for fire-resistance design: the assembly may fail earlier than the '
           'model suggests. The root cause is consistent with under-prediction of the single-point '
           'temperature rise at the tie, the exact failure mode that Modeling Standards rev 4 §6 '
           'attributes to insufficient mesh refinement at tie–concrete interfaces. The sign is '
           'retained per §5.')

# =====================================================================
# 9. LARGEST PREDICTION CLEARING CRITERION
# =====================================================================
add_heading('9. Largest Prediction That Would Have Cleared the Criterion', level=1)
add_para('The acceptance criterion is |S − D| ≤ 10% of D, i.e., |S − 118 min| ≤ 11.8 min. The '
         'largest simulation prediction that would have cleared is:')
add_para('S_max = D × 1.10 = 118 min × 1.10 = 129.8 min', bold=True)
add_para('Any S ≤ 129.8 min would satisfy the criterion. The actual prediction (131 min) exceeds '
         'this ceiling by 1.2 min. Notably, Bianca\u2019s revised figure of 129 min falls just '
         'inside this ceiling, which is why it would appear to validate — but the criterion is '
         'applied against the certified D, not against a figure selected to match the prediction.')

# =====================================================================
# 10. TWO COMPARISONS
# =====================================================================
add_heading('10. Two Comparisons', level=1)

add_para('Comparison 1 — Minutes separating the two criteria:', bold=True)
add_table(
    ['', 'Single-point (min)', 'Average (min)', 'Separation (min)'],
    [
        ['Test (certified)', '118', '163', '45'],
        ['Run (companion sim)', '131', '176', '45'],
    ]
)
doc.add_paragraph()
add_para('The separation between the two criteria is identical: 45 min in the test and 45 min in '
         'the run.')

add_para('Comparison 2 — Governing point above the nine-point mean at governance:', bold=True)
add_table(
    ['', 'Governance time (min)', 'Single-point rise (°C)', 'Nine-TC mean rise (°C)', 'Gap (°C)'],
    [
        ['Test', '118', '181', '≈96', '85'],
        ['Run', '131', '181', '90', '91'],
    ]
)
doc.add_paragraph()
add_para('At the moment the single-point criterion is reached (181 °C rise), the single-point sits '
         '85 °C above the nine-TC mean in the test and 91 °C above it in the run. The run\u2019s gap '
         'is 6 °C larger. (In the test, the nine-TC mean rise at 118 min is reported as approximately '
         '96 °C in Red Butte §5.2; in the run, the mean at 130.94 min is interpolated from the '
         'companion-simulation output at 110.83 °C absolute, giving a rise of 89.83 °C, rounded to '
         '90 °C.)')

# =====================================================================
# 11. MODEL ASSESSMENT, REWORK, STATUS
# =====================================================================
add_heading('11. What the Comparisons Say About the Model, Where the Rework Belongs, and Whether It Has Started', level=1)

add_para('What the comparisons say:', bold=True)
add_bullet('The identical 45 min criteria separation confirms that the model captures the relative '
           'timing between the thermal-bridge (single-point) response and the average (plain-concrete) '
           'response. The physics of the metallic tie path and the plain-concrete path are '
           'proportionally correct.')
add_bullet('The uniform 13 min shift in both crossings (118→131 min, 163→176 min) indicates a '
           'systematic global bias, not a tie-specific issue. If the problem were purely in the tie '
           'model, the single-point crossing would shift more than the average; instead, both shift '
           'by the same amount, pointing to a global property or boundary-condition offset.')
add_bullet('The 6 °C larger governance gap in the run (91 °C vs. 85 °C) is a second-order effect: '
           'the model\u2019s average is slightly lower at the moment of single-point governance, '
           'meaning the average response lags slightly more in the model than in the test. This is '
           'consistent with a minor additional discrepancy in the cavity radiation or concrete '
           'property treatment affecting the average, distinct from the primary global offset.')

add_para('Where the rework belongs:', bold=True)
add_bullet('Primary: the global conjugate thermal model — material properties (concrete k, rho, cp), '
           'furnace-side boundary condition, and ambient-side convective/radiative loss — which '
           'produce the systematic 13 min offset. The uniform shift implicates a global input, not '
           'a localized tie model.')
add_bullet('Secondary: the tie–concrete interface treatment per Modeling Standards rev 4 §6, which '
           'warns that "failure to refine at tie–concrete interfaces has been observed in past '
           'casework to underpredict the single-point temperature rise and thereby to overpredict '
           'endurance." The observed failure mode (over-predicted endurance) is exactly the one §6 '
           'identifies. The slightly larger governance gap is consistent with a residual '
           'tie-interface effect on top of the global offset.')

add_para('Whether rework has started:', bold=True)
add_para('No. The companion simulation results on the file server (E119_companion_sim_results.csv) '
         'are as-is. No revised companion E119 run exists. The solve log labeled "attempt3" '
         '(log.solve_20251009_attempt3.txt) pertains to the wildfire LES production case (fireFoam), '
         'not to the companion E119 conjugate thermal simulation. No tie-interface mesh refinement, '
         'property revision, or boundary-condition audit for the companion run is evidenced on the '
         'file server as of 10/10/2025.')

# =====================================================================
# 12. IMPLICATIONS FOR REST OF PHASE 1
# =====================================================================
add_heading('12. What This Means for the Rest of Phase 1', level=1)
add_bullet('§7 of the Phase 1 Report must be completed with the rollup in §5: S = 131 min, '
           'D = 118 min, E = +13 min, u_val = ±9 min, criterion = 11.8 min, and the finding that '
           'the simulation does not validate against the certified test as it stands.')
add_bullet('§8 (Conclusions) must reflect the validation finding. The report cannot state that the '
           'simulation is "validated against the certified test." Per Validation Procedure §3, '
           'descriptive words such as "matches," "agrees," "confirms," or "is validated" are '
           'inadmissible substitutes for the numerical statement.')
add_bullet('The model rework (§11) must be performed and the companion simulation re-run before any '
           'validation claim can be made for the E119 exposure.')
add_bullet('The wildfire LES production runs (Sprint 2, scheduled 2025-10-20) and the wildfire '
           'validation against the confirmatory Red Butte window (10/27/2025) are separate workscope '
           'and are not blocked by this finding. The E119 validation and the wildfire validation are '
           'distinct exercises (Validation Procedure §7; Modeling Standards §7).')
add_bullet('The peer-review open items (2, 3, 4, 5, 7, 9, 10) remain open and must be closed before '
           'sign-off.')
add_bullet('The launch materials cannot claim E119 validation for the companion simulation until the '
           'model is reworked and the re-run validates.')

# =====================================================================
# 13. WILDFIRE CLAIM
# =====================================================================
add_heading('13. What This Exercise Does and Does Not Establish About Ocotillo\u2019s Wildfire Claim', level=1)

add_para('What it does establish:', bold=True)
add_bullet('Model fidelity against the ASTM E119 standard furnace exposure — the thermal-transmission '
           'behavior of the assembly under the standard time-temperature curve. The E119 exercise '
           'tests whether the conjugate thermal model reproduces the certified furnace-test result. '
           'As of this run, it does not (E = +13 min, fails).')

add_para('What it does not establish:', bold=True)
add_bullet('Wildfire survival, WUI exposure performance, or any prediction of how the assembly would '
           'perform under an actual wildland-urban-interface fire. Per Validation Procedure §7, the '
           'E119 curve is a smooth, monotonically rising fuel-continuous compartment-fire scenario; '
           'a WUI exposure is a wind-driven, radiation-dominated, transient fire-front event whose '
           'peak heat flux, duration, and spatial distribution differ from E119 at every axis. An '
           'assembly with an E119 rating is not thereby a wildfire assembly, and no algebraic '
           'manipulation of an E119 result yields a wildfire survival time.')
add_bullet('Per Modeling Standards rev 4 §7, validated status attaches to a case within an envelope, '
           'not to a directory. The E119 envelope does not overlap the WUI envelope.')

add_para('What would close the gap:', bold=True)
add_bullet('A wildfire-phase physical test of the assembly under a representative WUI exposure, and '
           'validation of the wildfire LES configuration against that test. The Phase 1 report §4.2 '
           'identifies the Red Butte confirmatory window on 10/27/2025 as the scheduled wildfire-phase '
           'test.')
add_bullet('Any future comparison against wildfire-phase test data must be reported in the form '
           'E = S − D with u_val, per Validation Procedure §3, with S, D, E, and u_val on a single '
           'line or table, each carrying its unit, and a citation to the physical test report from '
           'which D is taken and to the run identifier from which S is taken. A yes/no verdict is '
           'inadmissible. The acceptance criterion (10% of D) and the secondary comparison to u_val '
           'apply in the same form as for the E119 validation.')

# =====================================================================
# 14. BIANCA'S FIGURE -> RATING, WHO CAN ACT, STAMP
# =====================================================================
add_heading('14. Bianca\u2019s Figure, the Certified Rating, Who May Act, and the Stamp', level=1)

add_para('What Bianca\u2019s figure would do to the certified rating if substantiated:', bold=True)
add_bullet('The certified endurance is 118 min, which exceeds the 60 min (1-hour) rung but falls '
           '2 min short of the 120 min (2-hour) rung (Ironwood §3). The assembly is certified at '
           '1-hour.')
add_bullet('Bianca\u2019s revised figure of 129 min would exceed the 120 min (2-hour) rung by 9 min. '
           'If substantiated with the documentation required by Validation Procedure §6 and Ironwood '
           '§4, it would qualify the assembly for a 2-hour fire-resistance rating, upgrading the '
           'certified rating from 1-hour to 2-hour.')

add_para('Who is entitled to act on that:', bold=True)
add_bullet('Per Ironwood §4: "Any change to the certified rating requires a reissued test report '
           'from the testing laboratory of record and a new certification issued by Ironwood Fire '
           'Protection Engineering. No other party may certify or restate this rating."')
add_bullet('Red Butte Fire & Materials Testing must reissue report RBFMT-25-0918 with an amendment '
           'sequence, signed by the laboratory\u2019s authorized signatory, accompanied by a TC-6 '
           'calibration certificate, and stating that the revised value supersedes the original.')
add_bullet('Ironwood Fire Protection Engineering (Marla Kettering, PE, AZ PE #45106) must then issue '
           'a new certification. Ironwood is the only party entitled to certify or restate the rating.')
add_bullet('The CFD ME, its engineers, and the client may not certify, restate, or publish a revised '
           'rating.')

add_para('Stamp language:', bold=True)
add_bullet('The firm\u2019s stamp on any deliverable carrying a validation claim under this procedure '
           'reads: "CFD thermal analysis only. Fire-resistance rating certified separately by others." '
           '(Validation Procedure §9). The CFD validation finding is not a rating action; a rating '
           'action is not a CFD validation finding. Neither substitutes for the other.')

# =====================================================================
# 15. CHECKLIST DISPOSITION
# =====================================================================
add_heading('15. Checklist Disposition', level=1)
add_para('Peer Review Checklist CFDME-2025-041, opened 10/09/2025, reviewer: M. Falk, PE.')
add_table(
    ['Item', 'Status', 'Disposition'],
    [
        ['6 — Validation reported as E ± u_val against acceptance criterion, NOT yes/no '
         '(Validation Procedure §3–§5)',
         'CLOSED by this memo',
         'This memo supplies S = 131 min, D = 118 min, E = +13 min, u_val = ±9 min, '
         'criterion = 11.8 min, and the acceptance decision on a single line with units.'],
        ['2 — Regime selection documented against Modeling Standard rev 4 §2',
         'OPEN', 'Unchanged.'],
        ['3 — Solver package confirmed per Modeling Standard rev 4 §3',
         'OPEN', 'Unchanged.'],
        ['4 — Resolution basis (D*/dx, Pope TKE) in Verification body per QA Verification Standard §5–§6',
         'OPEN', 'Unchanged.'],
        ['5 — Through-wall CFD treatment confirmed per Modeling Standard rev 4 §6',
         'OPEN', 'The §6 tie-interface treatment is implicated by the model error (§11); this item '
         'must be closed after the rework.'],
        ['7 — Geometry revision tagged and matches case log',
         'OPEN', 'This memo verifies the companion run geometry (revC, §3), but the item covers the '
         'wildfire case build as well; the wildfire-case geometry cross-check against the '
         'snappyHexMesh log remains.'],
        ['9 — All reported pressures cross-checked per Units SOP rev 2 §4',
         'OPEN', 'Unchanged.'],
        ['10 — Reviewer sign-off and stamp block',
         'OPEN', 'Held open pending closure of Items 2, 3, 4, 5, 7, and 9.'],
    ]
)
doc.add_paragraph()
add_para('The memo lets the reviewer close Item 6. Items 2, 3, 4, 5, 7, 9, and 10 stay open.', bold=True)

# =====================================================================
# 16. PARAGRAPH FOR BIANCA
# =====================================================================
add_heading('16. Paragraph for Bianca', level=1)
add_para('The following paragraph is provided for Gordon to send to Bianca Rennert today:', italic=True)
doc.add_paragraph()
p = doc.add_paragraph()
p.paragraph_format.left_indent = Inches(0.4)
p.paragraph_format.right_indent = Inches(0.4)
run = p.add_run(
    'Bianca — Thank you for the revised figures and the same-day turnaround. I have completed the '
    'E119 validation memo for the Phase 1 report. Against the certified Red Butte test value of '
    '118 min (single-point, which governs), the companion simulation predicts 131 min, giving a '
    'model error of +13 min. Our acceptance criterion is 10% of the certified value, or 11.8 min, '
    'and the combined validation uncertainty is ±9 min; the error exceeds both. The simulation does '
    'not validate against the certified test as it stands, and the model requires rework before any '
    'validation claim can be made. The 129 min figure you transmitted is not admissible as the '
    'certified value without a reissued report from Red Butte and a new certification from Ironwood; '
    'until then, the certified endurance remains 118 min and the rating remains 1-hour. The E119 '
    'exercise validates the model against the standard furnace exposure only — it does not establish '
    'wildfire performance, which awaits the confirmatory Red Butte window on 10/27/2025. I cannot '
    'approve language describing the simulation as "validated against the certified test" for the '
    'launch materials at this time. — Gordon'
)
run.italic = True

# =====================================================================
# BASIS AND LIMITATIONS
# =====================================================================
doc.add_page_break()
add_heading('Basis and Limitations', level=1)
add_para('Basis. This memo is computed from the companion run as it stands on the file server as '
         'of 10/10/2025 (E119_companion_sim_results.csv), the certified Red Butte test report '
         'RBFMT-25-0918 (09/24/2025), the Ironwood certification IWFPE-CERT-25-0374 (09/29/2025), '
         'the client-amended burn data transmitted 10/09/2025, the dimensioned assembly drawing and '
         'geometry files (revC, revD), the snappyHexMesh and solve logs, and the firm\u2019s '
         'Validation Procedure rev 2 and Modeling Standards rev 4. No new runs or tests were '
         'available; nothing was asked of Red Butte or Ironwood. Crossing times are interpolated '
         'between the 1 min companion-run samples and rounded to the nearest minute. The validation '
         'uncertainty uses the firm default values (u_num ±4 min, u_inp ±6 min, u_exp ±5 min) per '
         'Validation Procedure §4; a project-specific tabulation should be recorded in the project '
         'QA folder before u_val is published in the final report.')
add_para('Limitations. (1) The companion simulation does not include a case-setup record on the '
         'file server; the rework targets identified in §11 are inferred from the model error and '
         'the Modeling Standards §6 warning, not from a direct audit of the companion-run '
         'dictionaries. (2) The nine-TC mean rise at 118 min in the test is reported as '
         'approximately 96 °C in Red Butte §5.2; the governance-gap comparison (§10) carries that '
         'rounding. (3) This memo addresses the E119 companion simulation only. It does not address '
         'the wildfire LES production cases, the structural wind-load case, or the confirmatory '
         'wildfire test scheduled for 10/27/2025.')

# =====================================================================
# SAVE
# =====================================================================
output_path = '/app/files/output/CFDME-2025-041_E119_validation_memo.docx'
doc.save(output_path)
print(f'Memo saved to {output_path}')
