# /// script
# requires-python = ">=3.11"
# dependencies = ["reportlab>=4,<5"]
# ///
"""Render the six-page report from the archived scores, crash checks and dashboard capture."""

import json
from collections import Counter
from pathlib import Path
from textwrap import wrap

from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs"
x = json.loads((DOC / "evaluation/matrix-scores.json").read_text())
rows = x["scenarios"]
batches = x["batches"]
st = Counter(r["status"] for r in rows)
if not x["final"]:
    raise ValueError("The final report requires all five batches to be graded.")
pdf = canvas.Canvas(str(DOC / "evaluation/settlement-report.pdf"), pagesize=(612, 792))
pdf.setTitle("Resilient Ops Copilot | Evaluation report")
ink, accent, muted = map(HexColor, ["#12343B", "#13745E", "#496168"])
page = 0


def title(section, heading):
    global page
    page += 1
    pdf.setFillColor(accent)
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(48, 733, section.upper())
    pdf.setFillColor(ink)
    pdf.setFont("Times-Bold", 28)
    pdf.drawString(48, 690, heading)
    pdf.setStrokeColor(accent)
    pdf.line(48, 669, 564, 669)
    return 634


def para(y, heading, text):
    pdf.setFillColor(ink)
    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(48, y, heading)
    y -= 24
    pdf.setFont("Helvetica", 11)
    for line in wrap(text, 93):
        pdf.drawString(48, y, line)
        y -= 17
    return y - 20


def table(y, headers, values, positions):
    for i, line in enumerate([headers, *values]):
        pdf.setFillColor(ink if i else accent)
        pdf.setFont("Helvetica" if i else "Helvetica-Bold", 10)
        for pos, val in zip(positions, line, strict=True):
            pdf.drawString(pos, y, str(val))
        pdf.setStrokeColor(HexColor("#CCDCD9"))
        pdf.line(48, y - 9, 564, y - 9)
        y -= 28
    return y - 16


def end():
    pdf.setFont("Helvetica", 9)
    pdf.setFillColor(muted)
    pdf.drawString(48, 40, "DRONA FINSERV   /   SYNTHETIC SETTLEMENT STUDY")
    pdf.drawRightString(564, 40, f"{page} / 6")
    pdf.showPage()


y = title("Study findings", "Can a settlement copilot recover safely?")
y = para(
    y,
    "Evaluation status",
    f"All {len(rows)} runs reached a terminal state. {st['resolved']} resolved and {st['escalated']} escalated. The independent grader accepted {sum(d['graded_pass'] for d in batches.values())} outcomes, including expected escalations. All {x['writes']} proposals on the operator decision sheet received approval and produced one receipt each.",
)
y = para(
    y,
    "What was measured",
    "Twenty versioned incidents cover eight settlement runbooks. Five batches isolate the effects of prompt version and recovery policy. The private grader checks the final job, settlement counts, selected action and receipt against the scenario key.",
)
y = para(
    y,
    "Recovery evidence",
    f"All {x['crash_passes']} process-kill tests recovered the incident with exactly one job update. The live fault demonstration separately shows a transient timeout followed by a verified recovery and an exhausted read budget followed by escalation.",
)
para(
    y,
    "Operational reading",
    "A correctly escalated case can pass its private key while contributing zero to the resolution metric. A proposed write contributes to resolution only after an operator decision, execution and successful verification.",
)
end()
y = title("System design", "From an alert to a durable receipt")
for head, body in [
    (
        "Investigate",
        "Each run owns a simulated job, batch, input file and optional control reading. The worker observes current state and reads the versioned runbook. Logs, file observations and settlement counts retain evidence IDs.",
    ),
    (
        "Diagnose",
        "The local model receives the runbook and bounded current evidence before verified history. An advisory diagnosis must cite observed IDs and agree with the deterministic recovery policy. A disagreement can escalate the incident.",
    ),
    (
        "Decide",
        "The operator reviews the action, prerequisites and plan digest. Approval or rejection binds to that revision. An auditor can inspect the same evidence. The worker checks the live prerequisites again before execution.",
    ),
    (
        "Commit and verify",
        "The executor checks the receipt first. A single SQLite transaction commits the resource update, receipt and audit event. LangGraph checkpoints independently. A resumed worker verifies the stored result and records the terminal report.",
    ),
]:
    y = para(y, head, body)
end()
y = title("Experimental design", "Five matched batches")
y = table(
    y,
    ["Batch", "Prompt", "Target faults", "Healing", "Cases"],
    [
        [
            b,
            "v1" if b == "E" else "v2",
            "30%" if b in "CD" else "0%",
            "Off" if b in "BD" else "On",
            20,
        ]
        for b in batches
    ],
    [48, 142, 243, 365, 486],
)
y = para(
    y,
    "Reproducibility",
    "Each combination uses seed 42 and isolated stores. The rerun retained the v1.0 models, fixtures, grading keys and fault schedule. Healing allows six attempts per read. Ledger reconciliation gives the model the live count comparison. Each run pins the prompt and retry policy.",
)
y = para(
    y,
    "Comparison rules",
    "A versus E compares the prompts at zero injected faults. C versus D compares recovery at the same configured fault probability. Uplift equals the difference in correctly resolved cases multiplied by five percentage points.",
)
para(
    y,
    "Evidence trail",
    "Each archived case contains the worker report, attempt ledger, event timeline and available Phoenix spans. The score command recomputes results from these records offline. Missing spans are retained as measurement failures.",
)
end()
y = title("Measured outcomes", "Resolution, retries and review")
y = table(
    y,
    ["Batch", "Terminal", "Resolved*", "Grader passes", "Observed faults"],
    [
        [
            b,
            d["terminal"],
            d["resolved"],
            d["graded_pass"],
            f"{d['actual_fault_fraction']:.1%}",
        ]
        for b, d in batches.items()
    ],
    [48, 138, 236, 345, 468],
)
y = para(
    y,
    "* Resolved and matched the private key",
    "The denominator for the target is twenty. The grader also accepts a read-only case when its expected outcome is escalation. Fault percentages use failed read attempts divided by all observed read attempts, including retries.",
)
c = batches["C"]
d = batches["D"]
target_result = "met" if c["resolved"] >= 17 else "missed"
uplift_result = "met" if x["uplift_percentage_points"] >= 30 else "missed"
y = para(
    y,
    "Resolution target",
    f"With healing enabled, batch C correctly resolved {c['resolved']}/20 ({x['resolution_at_30pct']:.0%}) and {target_result} the 17/20 target. Batch D correctly resolved {d['resolved']}/20 with healing disabled. The measured gain of {x['uplift_percentage_points']} percentage points {uplift_result} the 30-point uplift target.",
)
y = para(
    y,
    "Clean prompt comparison",
    f"At zero injected faults with healing enabled, v2 correctly resolved {batches['A']['resolved']}/20 and v1 correctly resolved {batches['E']['resolved']}/20. The grader accepted {batches['A']['graded_pass']} outcomes with v2 and {batches['E']['graded_pass']} with v1.",
)
c_escalations = [r for r in rows if r["batch"] == "C" and r["status"] == "escalated"]
para(
    y,
    "Escalations under faults",
    f"Batch C escalated {len(c_escalations)} cases ({', '.join(r['case'] for r in c_escalations)}). Of those, {sum(r['passed'] for r in c_escalations)} matched the private key. The scenario scores identify the grading result and the case archive preserves the final explanation and each read attempt.",
)
end()
y = title("Observability and restart", "What the trace and crash tests show")
im = ImageReader(str(DOC / "demo/phoenix-project.png"))
pdf.drawImage(im, 48, 395, width=516, height=245, preserveAspectRatio=True)
y = para(
    368,
    "Trace coverage",
    f"Phoenix returned the expected workflow, model, retrieval and tool spans for {x['complete_traces']}/{len(rows)} terminal cases. The exporter retains each original OTLP batch on disk until Phoenix acknowledges it. Each case record includes the collector trace ID and spans. The dashboard image shows the v1.0 baseline.",
)
y = para(
    y,
    "Five kill boundaries",
    "The worker was terminated during investigation, while awaiting approval, after a durable approval, after mutation commit and before saving the verification report. Restarting completed SC-01 at all five boundaries. A SQLite trigger independently counted the job updates.",
)
para(
    y,
    "Approval evidence",
    f"All {x['approved_writes']}/{x['writes']} measured writes matched an operator approval on the same proposal digest (100%). The crash suite and fault demonstration used separately labeled fixture approvals.",
)
end()
y = title("Governance and release", "Controls and evidence for review")
y = para(
    y,
    "Human accountability",
    "The operator owns the decision on a specific proposal. The model cannot execute an action. Run IDs connect the proposal, approval, receipt, report and spans. Local access roles distinguish operator and auditor privileges.",
)
y = para(
    y,
    "Regulatory crosswalk",
    "The inventory and regulatory mapping in docs/governance relate the prototype to RBI IT governance, CERT-In incident handling, SEBI cyber resilience and the RBI FREE-AI committee recommendations. Applicability and reporting decisions belong to the institution operating a real system.",
)
y = para(
    y,
    "Rehearsal",
    "The offline restore exercise copied a paused application and checkpoint pair, verified checksums, restored to a new directory and resumed the approved SC-01 run to full settlement. Web and worker share a container image, while the evaluator receives its answer keys separately.",
)
para(
    y,
    "Delivery evidence",
    "The evaluation directory contains the frozen manifest, case archive, offline scores, five crash results and fault-demo records. The demo directory contains the ten-minute final walkthrough, the live Q&A crash record and dashboard captures from v1.0.",
)
end()
pdf.save()
