#!/usr/bin/env python3
"""Generate the Halbray pre-PTO backfeed reply letter as a .docx."""
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH

doc = Document()

# ---- Base style ----
style = doc.styles['Normal']
style.font.name = 'Calibri'
style.font.size = Pt(11)
style.paragraph_format.space_after = Pt(8)
style.paragraph_format.line_spacing = 1.08

for s in doc.sections:
    s.top_margin = Inches(1.0)
    s.bottom_margin = Inches(1.0)
    s.left_margin = Inches(1.0)
    s.right_margin = Inches(1.0)


def para(text="", bold=False, italic=False, align=None, space_after=8, space_before=0, size=None):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.space_before = Pt(space_before)
    if align is not None:
        p.alignment = align
    r = p.add_run(text)
    r.bold = bold
    r.italic = italic
    if size is not None:
        r.font.size = Pt(size)
    return p


def bullet(text, bold_lead=None):
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.space_after = Pt(3)
    if bold_lead:
        r = p.add_run(bold_lead)
        r.bold = True
        p.add_run(text)
    else:
        p.add_run(text)
    return p


# ---- Letterhead ----
para("ALLENIOM UTILITIES — DER PROGRAM OFFICE", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER,
     space_after=2, size=13)
para("4200 Veldmere Boulevard, Halston, Alleron 01HA  ·  (612) 555-0100  ·  der.program@alleniom.com",
     align=WD_ALIGN_PARAGRAPH.CENTER, space_after=14, size=9)

# ---- Date ----
para("July 14, 2025", space_after=12)

# ---- Recipient ----
para("Imogen Strathe", space_after=0)
para("Project Manager", space_after=0)
para("Halbray Community Solar LP", space_after=0)
para("6120 Halbray Road, Kelloway Township, Alleron 07KT", space_after=12)

# ---- Re line ----
p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(12)
r = p.add_run("Re:  ")
r.bold = True
r2 = p.add_run("Pre-PTO backfeed — Halbray Field Solar Site 3 (PXA-2024-0002), "
               "feeder ALN-159 — requested for July 29, 2025")
r2.bold = True

# ---- Salutation ----
para("Dear Ms. Strathe,", space_after=10)

# ---- Body ----
para("Thank you for your letter of July 9, 2025, requesting that Alleniom energize the "
     "step-up transformer and ac collection system at Halbray Field Solar Site 3 from "
     "feeder ALN-159 on July 29, 2025, for the pre-PTO backfeed provided in your executed "
     "Interconnection Service Agreement.")

para("We can proceed with the backfeed on July 29, 2025, with one item on the engineering "
     "record still to be cleared: the Kelloway Township final electrical approval under "
     "permit EP-25-0418. Every other prerequisite the backfeed requires is complete or has "
     "been accepted, or is under separate review by the Alleniom groups named below.")

# Basis
p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(8)
p.add_run("Basis. ").bold = True
p.add_run("The pre-PTO backfeed term of ISA-Halbray-Field-Site-3 (executed 11/18/2024) allows "
         "the Company, on the interconnection customer's written request, to energize your "
         "facilities — the step-up transformer and the ac collection system — from feeder "
         "ALN-159 for construction and commissioning power before permission to operate, with "
         "the generating facility disabled and not operating in parallel. Your July 9 letter "
         "is that written request. Distribution Operations performs the switching for a "
         "backfeed under its own switching order.")

para("Our commissioning record (CX-HB-03 Rev 0, 07/14/2025) shows the backfeed prerequisites "
     "on the engineering record are in place:")
bullet("Interconnection Service Agreement executed 11/18/2024.")
bullet("Utility RTU installed and end-to-end point-to-point tested, accepted by SCADA/EMS "
       "Engineering (Marcus Deele), 07/02/2025 — TCS-02 \u00a73.6.")
bullet("POI recloser settings and protection coordination study issued by Distribution "
       "Protection Engineering (N. Achterberg, P.E.), 06/16/2025 — DPS-07 \u00a75.1.")
bullet("POI recloser site acceptance, items 1 to 7, complete and accepted in writing by "
       "Distribution Protection Engineering (N. Achterberg, P.E.), 07/07/2025 — DPS-07 \u00a76.2.")
bullet("Revenue meter RM-0002 set by Alleniom Metering, 07/08/2025.")
bullet("Inverter certified-equipment check complete: the eight Nordreem NG-XT-225 and four "
       "NG-XT-125 inverters are listed on the current Certified Equipment List, CEL-2025-Q2 "
       "— ENG-PRC-014 \u00a74.1.")

para("The site carries no screening flag (it is not on the Abnormality Hold List) and no "
     "standards-conflict hold (it is not on the Standards Conflict Hold List), and it is not "
     "on the SOC PTO-Hold log. Live-telemetry confirmation by the System Operations Center and "
     "the witness-test determination are conditions of permission to operate, not of the "
     "backfeed; they fall due when you request PTO (TCS-02 \u00a75; ENG-PRC-014 \u00a74.1).")

# What stands in the way
p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(6)
p.paragraph_format.space_before = Pt(4)
p.add_run("What stands in the way. ").bold = True
p.add_run("One item on the record stands in the way:")

p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(8)
p.paragraph_format.left_indent = Inches(0.25)
r = p.add_run("Kelloway Township final electrical approval (permit EP-25-0418). ")
r.bold = True
p.add_run("The Township's electrical permit for the installation states that \u201cNo permitted "
         "work shall be energized before final approval.\u201d The backfeed energizes permitted "
         "work: the permit's scope covers the ac collection system, the 2,500 kVA step-up "
         "transformer and its 13.2 kV interconnection — exactly the equipment the backfeed "
         "would energize. The final inspection is booked for July 24, 2025, five days before "
         "the date you requested; as of this letter (July 14, 2025) the final approval is not "
         "yet in hand.")

p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(6)
p.add_run("What has to be done, and by whom, before July 29, 2025:").bold = True

bullet("The permit holder, Tamsworth Electrical Constructors Inc. (Alleron Electrical "
       "Contractor Lic. #EC-11847), must complete the final inspection booked for July 24, "
       "2025 and obtain the Township's Certificate of Final Approval, issued by the "
       "Electrical Inspector (Graham Telford). Any corrections found at inspection must be "
       "resolved and the approval issued before the backfeed.")
bullet("Halbray Community Solar LP, as property owner and interconnection customer, must "
       "deliver a copy of that final approval to Alleniom (Commissioning, DER Program Office) "
       "before the backfeed.")

para("If the July 24 inspection passes and the final approval reaches us in time, nothing "
     "else on the engineering record prevents the July 29 backfeed. If the inspection is "
     "delayed or finds corrections, the July 29 date will slip by the same amount; please tell "
     "us at once if the inspection date moves.")

# Under separate review
p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(6)
p.paragraph_format.space_before = Pt(4)
p.add_run("Under separate review. ").bold = True
p.add_run("The following are owned by other Alleniom groups and are outside the records before "
         "me, so this letter does not turn on them; the final go/no-go for July 29 will also "
         "depend on them:")
bullet("The site's RTU and POI recloser, accepted by SCADA/EMS Engineering and Distribution "
       "Protection Engineering.")
bullet("The recloser settings and protection coordination study, issued by Distribution "
       "Protection Engineering and held outside these records.")
bullet("The backfeed switching, which Distribution Operations performs under its own "
       "switching order; Commissioning will confirm the switching date with Distribution "
       "Operations once the final approval is in.")
bullet("The site's queue position, under Meera Vellanki's weekly queue reports.")
bullet("The system impact study and its conditions, held by Interconnection Studies outside "
       "these records.")

# Basis and assumptions
p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(8)
p.paragraph_format.space_before = Pt(4)
p.add_run("Basis and assumptions. ").bold = True
p.add_run("This letter is based on the Alleniom engineering record as it stands on July 14, 2025. "
         "Records reviewed: ISA-Halbray-Field-Site-3 (executed 11/18/2024); Kelloway Township "
         "electrical permit EP-25-0418 (issued 05/12/2025); Commissioning Checklist CX-HB-03 Rev 0 "
         "(07/14/2025); the Halbray construction records (equipment schedule E-201, auxiliary power "
         "and controls E-202, tracker row wiring E-203, inverter skid schedule E-301, all Rev B, "
         "06/20/2025); and the program standards DIS-01 Rev 4, DPS-07 Rev 2, TCS-02 Rev 1, "
         "ENG-PRC-014 Rev 3, and CEL-2025-Q2 (current edition; CEL-2024-Q4 is superseded and was "
         "not used). The Abnormality Hold List, the Standards Conflict Hold List, and the SOC "
         "PTO-Hold log, all dated 07/14/2025, were checked and carry no entry for PXA-2024-0002.")

para("Assumptions: (a) the backfeed energizes only the step-up transformer and the ac collection "
     "system, with the inverters disabled and no parallel operation, as your letter and the ISA "
     "pre-PTO backfeed term provide; (b) conditions expressly tied to permission to operate \u2014 "
     "SOC live-telemetry confirmation (TCS-02 \u00a75) and the witness-test determination "
     "(ENG-PRC-014 \u00a74.1) \u2014 are not backfeed prerequisites and fall due at the PTO request; "
     "(c) the records listed above are current as of 07/14/2025.")

para("Limitations: the site\u2019s RTU and POI recloser, the recloser settings and protection "
     "coordination study, the backfeed switching, the queue position, and the system impact study "
     "and its conditions are under separate review by the Alleniom groups named above and are held "
     "outside the records before me; the final go/no-go for July 29 also depends on them. This "
     "letter does not authorize operation in parallel or constitute permission to operate.")

# Close
para("Please send the final approval to der.program@alleniom.com, or to me directly, as soon "
     "as it is issued. Once we have it, Commissioning will confirm the July 29 backfeed date "
     "with Distribution Operations and advise you. If anything on your side moves the July 24 "
     "inspection, let us know immediately so we can hold or reschedule the date.")

para("Sincerely,", space_before=10, space_after=20)

para("S. Rennick", space_after=0)
para("Commissioning, DER Program Office", space_after=0)
para("Alleniom Utilities", space_after=0)
para("der.program@alleniom.com  ·  (612) 555-0100", space_after=0)

doc.save("/filesystem/Halbray_Backfeed_Reply.docx")
print("Saved /filesystem/Halbray_Backfeed_Reply.docx")
print("Paragraph count:", len(doc.paragraphs))
