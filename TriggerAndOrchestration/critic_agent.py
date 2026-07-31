"""Critic Agent: reviews all 5 producer outputs together and assigns Green/Amber/Red badges.

Also `finalize`, the fan-in node that validates the handoff into a FinalReport and
auto-exports it to Markdown (PDF/Jira export stay on-demand, see export_tools.py).
"""

import json
import logging
from datetime import datetime, timezone
from pathlib import Path

from langchain_openai import ChatOpenAI

from agent_schemas import CriticReview, FinalReport
from export_tools import export_markdown

logger = logging.getLogger(__name__)

EXPORTS_DIR = Path(__file__).parent / "exports"

CRITIC_MODEL = "gpt-4o-mini"

CRITIC_SYSTEM_PROMPT = (
    "You are the Critic Agent for an engineering intake pipeline. You review five artifacts "
    "produced by other agents (Planning, Scheduling, Architecture, PoC, Tech Stack) for a single "
    "new BRD, and assign each a badge: Green (complete, internally consistent, well-grounded), "
    "Amber (mostly fine, but minor gaps, inconsistencies, or grounding concerns), or Red (major "
    "gaps, contradictions, or ungrounded/generic content).\n\n"
    "HARD RULE: any artifact whose `grounded` field is false must be capped at Amber at most, "
    "regardless of how well-written it reads — an ungrounded artifact can never be Green.\n\n"
    "Also check cross-artifact consistency: e.g. whether Scheduling's total_weeks is roughly "
    "consistent with the PoC's duration_weeks plus the remaining phases, and whether the Tech "
    "Stack recommendations align with the Architecture's components. Set overall_badge to the "
    "worst of the five (Red if any is Red, else Amber if any is Amber, else Green), and give a "
    "short overall_feedback summarizing the review."
)


def _artifact_block(name: str, output: dict) -> str:
    return f"### {name}\n{json.dumps(output, indent=2)}"


def critic_agent(state: dict) -> dict:
    artifacts = {
        "Planning": state.get("planning_output", {}),
        "Scheduling": state.get("scheduling_output", {}),
        "Architecture": state.get("architecture_output", {}),
        "PoC": state.get("poc_output", {}),
        "Tech Stack": state.get("techstack_output", {}),
    }
    blocks = "\n\n".join(_artifact_block(name, output) for name, output in artifacts.items())
    prompt = f"{CRITIC_SYSTEM_PROMPT}\n\n{blocks}"

    llm = ChatOpenAI(model=CRITIC_MODEL, temperature=0).with_structured_output(CriticReview)
    review: CriticReview = llm.invoke(prompt)
    review_dict = review.model_dump()

    payload = {
        "agent": "critic_agent",
        "event": "artifact_review",
        "doc_id": state.get("doc_id"),
        "overall_badge": review_dict["overall_badge"],
        "review": review_dict,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    if review_dict["overall_badge"] == "Green":
        logger.info(json.dumps(payload))
    else:
        logger.warning(json.dumps(payload))

    return {"critic_review": review_dict}


def finalize(state: dict) -> dict:
    report = FinalReport(
        doc_id=state["doc_id"],
        generated_at=datetime.now(timezone.utc).isoformat(),
        validation_result=state["validation_result"],
        retrieved_sources=state.get("retrieved_examples", []),
        planning_output=state.get("planning_output", {}),
        scheduling_output=state.get("scheduling_output", {}),
        architecture_output=state.get("architecture_output", {}),
        poc_output=state.get("poc_output", {}),
        techstack_output=state.get("techstack_output", {}),
        critic_review=state.get("critic_review", {}),
    )
    report_dict = report.model_dump()

    markdown_path = export_markdown(report_dict, EXPORTS_DIR)
    logger.info("Final report for '%s' auto-exported to %s", report.doc_id, markdown_path)

    return {"final_report": report_dict}
