"""The five parallel producer agents: Planning, Scheduling, Architecture, PoC, Tech Stack.

Each is a thin LangGraph node that hands the new BRD text + RAG few-shot context to an
LLM constrained to a Pydantic output schema via `.with_structured_output(...)`. Citations
are re-validated in code afterward rather than trusted at face value from the model.
"""

import logging
from typing import List, Type

from langchain_openai import ChatOpenAI
from pydantic import BaseModel

from agent_schemas import (
    ArchitectureOutput,
    PlanningOutput,
    PoCOutput,
    SchedulingOutput,
    TechStackOutput,
)

logger = logging.getLogger(__name__)

MODEL_NAME = "gpt-4o-mini"

ROLE_PROMPTS = {
    "planning": (
        "You are the System Planning agent for an engineering intake pipeline. Given a new "
        "Business Requirements Document and reference projects retrieved from the org's past "
        "BRD/TRD corpus, produce a project plan: objectives, phases (name + description), and "
        "assumptions. Ground your plan in the reference projects where relevant."
    ),
    "scheduling": (
        "You are the Scheduling agent. Given a new BRD and reference projects, produce a phased "
        "schedule: phases (name, duration_weeks, deliverable) and a total_weeks estimate. Prefer "
        "durations consistent with the reference projects' actual schedules when the work is similar."
    ),
    "architecture": (
        "You are the Architecture agent. Given a new BRD and reference projects (including their "
        "TRDs), propose a high-level architecture: components (name + description), a short "
        "data_flow_summary, and key_decisions. Reuse patterns from the reference TRDs where they fit."
    ),
    "poc": (
        "You are the Proof-of-Concept (PoC) agent. Given a new BRD and reference projects, define a "
        "PoC: objective, duration_weeks, in_scope, out_of_scope, and success_criteria. Base scope "
        "and duration on how similar past PoCs were sized when relevant."
    ),
    "techstack": (
        "You are the Tech Stack Recommendation agent. Given a new BRD and reference projects "
        "(including their TRDs' technology choices), recommend a stack: a list of "
        "{layer, technology, justification}. Prefer technologies the org has already used "
        "successfully in similar reference projects, and say so in the justification."
    ),
}

OUTPUT_MODELS: dict[str, Type[BaseModel]] = {
    "planning": PlanningOutput,
    "scheduling": SchedulingOutput,
    "architecture": ArchitectureOutput,
    "poc": PoCOutput,
    "techstack": TechStackOutput,
}

CITATION_INSTRUCTION = (
    "\n\nIn the `citations` field, list individual document filenames you actually drew on — for "
    "example \"BRD_04_Shipment_Tracking_Predictive_ETA.md\" or \"TRD_04_Shipment_Tracking_Predictive_ETA.md\" "
    "— one filename per list item, copied exactly from the 'source: <brd_doc_id> / <trd_doc_id>' lines "
    "above. Do NOT combine a BRD and TRD filename into a single string, do not invent a filename, and "
    "leave `citations` empty if you did not draw on any reference project."
)

NO_EXAMPLES_TEXT = "No similar past projects were found in the org's corpus; use general best practices."


def format_fewshot_block(examples: List[dict]) -> str:
    if not examples:
        return NO_EXAMPLES_TEXT

    blocks = []
    for i, ex in enumerate(examples, start=1):
        blocks.append(
            f"### Reference Project {i} (source: {ex['brd_doc_id']} / {ex['trd_doc_id']}, "
            f"domain={ex['domain']}, budget_tier={ex['budget_tier']}, timeline_weeks={ex.get('timeline_weeks')})\n"
            f"BRD excerpt:\n{ex['brd_text']}\n\nTRD excerpt:\n{ex['trd_text']}"
        )
    return "\n\n".join(blocks)


def _valid_doc_ids(examples: List[dict]) -> set:
    ids = set()
    for ex in examples:
        ids.add(ex["brd_doc_id"])
        ids.add(ex["trd_doc_id"])
    return ids


def run_producer_agent(role_key: str, brd_text: str, examples: List[dict]) -> dict:
    system_prompt = ROLE_PROMPTS[role_key]
    output_model = OUTPUT_MODELS[role_key]
    fewshot_block = format_fewshot_block(examples)

    prompt = (
        f"{system_prompt}{CITATION_INSTRUCTION}\n\n"
        f"## Reference Projects\n{fewshot_block}\n\n"
        f"## New BRD\n{brd_text}"
    )

    try:
        llm = ChatOpenAI(model=MODEL_NAME, temperature=0.3).with_structured_output(output_model)
        result: BaseModel = llm.invoke(prompt)
        output = result.model_dump()
    except Exception:
        logger.warning("Producer agent '%s' failed, returning ungrounded fallback", role_key, exc_info=True)
        output = output_model.model_construct(**{f: _empty_value(f, output_model) for f in output_model.model_fields}).model_dump()
        output["citations"] = []
        output["error"] = "generation_failed"

    valid_ids = _valid_doc_ids(examples)
    filtered_citations = [c for c in output.get("citations", []) if c in valid_ids]
    output["citations"] = filtered_citations
    output["grounded"] = bool(filtered_citations)
    return output


def _empty_value(field_name: str, model: Type[BaseModel]):
    """Best-effort empty default per field type, used only on the producer-failure fallback path."""
    annotation = model.model_fields[field_name].annotation
    origin = getattr(annotation, "__origin__", None)
    if origin is list:
        return []
    if annotation is int:
        return 0
    if annotation is str:
        return ""
    return None


def planning_agent(state: dict) -> dict:
    return {"planning_output": run_producer_agent("planning", state["doc_text"], state.get("retrieved_examples", []))}


def scheduling_agent(state: dict) -> dict:
    return {"scheduling_output": run_producer_agent("scheduling", state["doc_text"], state.get("retrieved_examples", []))}


def architecture_agent(state: dict) -> dict:
    return {"architecture_output": run_producer_agent("architecture", state["doc_text"], state.get("retrieved_examples", []))}


def poc_agent(state: dict) -> dict:
    return {"poc_output": run_producer_agent("poc", state["doc_text"], state.get("retrieved_examples", []))}


def techstack_agent(state: dict) -> dict:
    return {"techstack_output": run_producer_agent("techstack", state["doc_text"], state.get("retrieved_examples", []))}
