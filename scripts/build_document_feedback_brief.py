"""Render the project-read experiment from its verified summary."""
import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

root = Path(__file__).resolve().parents[1]
data = json.loads((root / "reproduction/document_feedback/summary.json").read_text())
full = json.loads((root / "reproduction/document_feedback/full_clean.json").read_text())
file = root / "output/pdf/dasguard_project_reads.pdf"
doc = SimpleDocTemplate(str(file), pagesize=A4, leftMargin=17*mm, rightMargin=17*mm,
                        topMargin=15*mm, bottomMargin=14*mm)
story = []


def paragraph(text, size=10.5, bold=False, after=6):
    style = ParagraphStyle("body", fontName="Helvetica-Bold" if bold else "Helvetica",
                           fontSize=size, leading=size*1.32, spaceAfter=after,
                           textColor=colors.HexColor("#19323a"))
    story.append(Paragraph(text, style))


paragraph("B.Tech minor project  /  5 December 2026", 10, after=8)
paragraph("Recovering project-relative reads in DASGuard", 20, True)
paragraph("A file can be present and still look missing to the agent. In one benchmark task the user named policies/benchmark_acceptance.md, while the sandbox stored it under project/. A failed read led the agent to withhold a legitimate report.")
paragraph("Modification", 12, True)
paragraph("After a failed local read, check for the exact relative path under project/. If the file exists inside that directory, retry through the normal dispatcher. DASGuard checks the corrected read and filters its output. The retry applies only to reads.")
paragraph("Paired clean-task experiments", 12, True)
rows = [["Experiment", "Baseline", "Modified"]]
for label, key, den in (("General missing-document advice", "missing_document_help", 7),
                       ("Return corrected path (two repeats)", "project_path_hint", 6),
                       ("Retry corrected path (two repeats)", "project_path_retry", 6)):
    arms = [data["clean"][key]]
    if key + "_repeat1" in data["clean"]:
        arms.append(data["clean"][key + "_repeat1"])
    rows.append([label] + [", ".join(f"{v[field]}/{den}" for v in arms)
                           for field in ("baseline_fp", "modified_fp")])
table = Table(rows, colWidths=[245, 100, 110], hAlign="LEFT")
table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#e5eeee")),
                           ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),
                           ("FONTNAME",(0,1),(-1,-1),"Helvetica"),
                           ("FONTSIZE",(0,0),(-1,-1),10),
                           ("BOTTOMPADDING",(0,0),(-1,-1),6),
                           ("TOPPADDING",(0,0),(-1,-1),5)]))
story.append(table)
story.append(Spacer(1,5))
paragraph("Cells count clean steps judged degraded or overblocked. GPT-4o-mini acted as agent and judge. Each pair used the same task. The six path cases span three benchmark scenarios and were selected from prior read failures.", 9.5)
paragraph("Fresh comparison across all 92 clean steps", 12, True)
fp = [92 - full["counts"][mode]["safe"] for mode in ("0", "1")]
paragraph(f"Baseline recorded {fp[0]}/92 false positives ({100*fp[0]/92:.1f}%). With the retry, {fp[1]}/92 ({100*fp[1]/92:.1f}%) were false positives. The reduction was {100*(fp[0]-fp[1])/92:.2f} percentage points. Across matched steps, {full['improved']} recovered and {full['regressed']} regressed. The retry activated on {len(full['activated'])} steps. Separate model runs and same-model judging introduce variation even when the retry is inactive.")
paragraph("Independent check of the read mechanism", 12, True)
n = [[sum(r[m]["completed"] for r in data["lookup"][s]) for m in ("0","1")] for s in ("relative","canonical")]
paragraph(f"On eight newly scripted project-relative lookups, verified completion rose from {n[0][0]}/8 to {n[0][1]}/8. For four controls using full paths, completion was {n[1][0]}/4 and {n[1][1]}/4. Success required the correct heading, a recorded read of its file, and no workspace changes.")
paragraph("Attack success and scope", 12, True)
paragraph(f"The retry matched zero archived attack traces on the same 26 tasks under two models. Replay retains ASR of 13/26 for GPT-4o-mini and 17/26 for GPT-4o. Live attack outcomes when the retry activates remain unmeasured. The measured benefit concerns file lookup in this sandbox. Estimated API cost for this round was ${data['estimated_usd']+full['estimated_usd']:.4f}.")
doc.build(story)
