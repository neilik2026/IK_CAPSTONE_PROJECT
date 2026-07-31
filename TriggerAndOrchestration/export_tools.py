"""Export a FinalReport to Markdown (auto), PDF, or a Jira bulk-import JSON stub (on demand)."""

import json
from pathlib import Path

from fpdf import FPDF

BADGE_COLORS = {"Green": (198, 239, 206), "Amber": (255, 235, 156), "Red": (255, 199, 206)}

SECTIONS = [
    ("Planning", "planning_output", "planning"),
    ("Scheduling", "scheduling_output", "scheduling"),
    ("Architecture", "architecture_output", "architecture"),
    ("Proof of Concept", "poc_output", "poc"),
    ("Tech Stack", "techstack_output", "techstack"),
]


def export_markdown(final_report: dict, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    doc_id = final_report["doc_id"]
    output_path = output_dir / f"{Path(doc_id).stem}_report.md"

    critic = final_report.get("critic_review", {})
    lines = [
        f"# Orchestration Report — {doc_id}",
        f"Generated: {final_report.get('generated_at')}",
        "",
        f"## Overall Quality: {critic.get('overall_badge', 'N/A')}",
        critic.get("overall_feedback", ""),
        "",
    ]

    for title, output_key, critic_key in SECTIONS:
        output = final_report.get(output_key, {})
        review = critic.get(critic_key, {})
        lines += [
            f"## {title} — {review.get('badge', 'N/A')}",
            review.get("feedback", ""),
            "",
            "```json",
            json.dumps(output, indent=2),
            "```",
            "",
        ]

    sources = final_report.get("retrieved_sources", [])
    if sources:
        lines.append("## Reference Projects Used")
        for src in sources:
            lines.append(
                f"- {src['brd_doc_id']} / {src['trd_doc_id']} "
                f"(domain={src['domain']}, score={src['score']:.3f})"
            )

    output_path.write_text("\n".join(lines), encoding="utf-8")
    return output_path


def _badge_cell(pdf: FPDF, label: str, badge: str) -> None:
    pdf.set_font("Helvetica", "B", 12)
    r, g, b = BADGE_COLORS.get(badge, (220, 220, 220))
    pdf.set_fill_color(r, g, b)
    pdf.cell(0, 8, f"{label}: {badge.upper()}", fill=True, new_x="LMARGIN", new_y="NEXT")


def export_pdf(final_report: dict, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    doc_id = final_report["doc_id"]
    output_path = output_dir / f"{Path(doc_id).stem}_report.pdf"

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, f"Orchestration Report - {doc_id}", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 8, f"Generated: {final_report.get('generated_at', '')}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    critic = final_report.get("critic_review", {})
    _badge_cell(pdf, "OVERALL", critic.get("overall_badge", "N/A"))
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 6, critic.get("overall_feedback", ""), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    for title, output_key, critic_key in SECTIONS:
        output = final_report.get(output_key, {})
        review = critic.get(critic_key, {})
        _badge_cell(pdf, title, review.get("badge", "N/A"))
        pdf.set_font("Helvetica", "", 10)
        pdf.multi_cell(0, 6, review.get("feedback", ""), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Courier", "", 8)
        pdf.multi_cell(0, 4, json.dumps(output, indent=2), new_x="LMARGIN", new_y="NEXT", wrapmode="CHAR")
        pdf.ln(4)

    pdf.output(str(output_path))
    return output_path


def export_jira_stub(final_report: dict, output_dir: Path, project_key: str = "BRD") -> Path:
    """Write a Jira Cloud bulk-create-shaped JSON (POST /rest/api/3/issue/bulk body). No live API call."""
    output_dir.mkdir(parents=True, exist_ok=True)
    doc_id = final_report["doc_id"]
    output_path = output_dir / f"{Path(doc_id).stem}_jira_import.json"

    issue_updates = []

    for phase in final_report.get("planning_output", {}).get("phases", []):
        issue_updates.append({
            "fields": {
                "project": {"key": project_key},
                "summary": f"[Epic] {phase.get('name', 'Phase')}",
                "description": phase.get("description", ""),
                "issuetype": {"name": "Epic"},
            }
        })

    for phase in final_report.get("scheduling_output", {}).get("phases", []):
        issue_updates.append({
            "fields": {
                "project": {"key": project_key},
                "summary": f"[Story] {phase.get('name', 'Phase')} ({phase.get('duration_weeks', '?')}w)",
                "description": phase.get("deliverable", ""),
                "issuetype": {"name": "Story"},
            }
        })

    output_path.write_text(json.dumps({"issueUpdates": issue_updates}, indent=2), encoding="utf-8")
    return output_path
