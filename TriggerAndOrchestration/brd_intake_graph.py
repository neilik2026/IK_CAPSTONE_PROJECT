"""LangGraph pipeline shared by the CLI chatbot and the Streamlit GUI.

Graph:
    START -> guardrails_and_safety_agent
    guardrails_and_safety_agent --(pass)--> retrieve_context --(fan-out)--> {
        planning_agent, scheduling_agent, architecture_agent, poc_agent, techstack_agent
    } --(fan-in)--> critic_agent -> finalize -> respond -> END
    guardrails_and_safety_agent --(fail)--> respond -> END

The guardrails check is deterministic (see guardrails_safety_agent.py). Orchestration
(RAG retrieval + the 5 parallel producer agents + Critic Agent review) only runs when
guardrails pass. The LLM rephrase in `respond` is used only on the guardrails-fail path;
the pass path renders a deterministic summary from the validated FinalReport instead,
since precision/citations matter more than friendly prose for a decision-ready artifact.
"""

import json
import logging
import os
from dataclasses import asdict
from typing import Annotated, Literal, TypedDict

from langchain_core.messages import AIMessage, BaseMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from pinecone import Pinecone

import rag_retrieval
from critic_agent import EXPORTS_DIR, critic_agent, finalize
from guardrails_safety_agent import log_validation_result, validate_brd_text
from producer_agents import (
    architecture_agent,
    planning_agent,
    poc_agent,
    scheduling_agent,
    techstack_agent,
)

logger = logging.getLogger(__name__)

_pinecone_index = None
_embeddings = None


class ChatState(TypedDict, total=False):
    messages: Annotated[list[BaseMessage], add_messages]
    doc_id: str
    doc_text: str
    validation_result: dict
    retrieved_examples: list[dict]
    planning_output: dict
    scheduling_output: dict
    architecture_output: dict
    poc_output: dict
    techstack_output: dict
    critic_review: dict
    final_report: dict


def guardrails_and_safety_agent(state: ChatState) -> dict:
    """Node: run the deterministic BRD section check and log the JSON result."""
    result = validate_brd_text(state["doc_id"], state["doc_text"])
    log_validation_result(result)
    return {"validation_result": asdict(result)}


def _get_pinecone_index():
    global _pinecone_index
    if _pinecone_index is None:
        pc = Pinecone(api_key=os.environ["PINECONE_API_KEY"])
        _pinecone_index = pc.Index(os.environ["PINECONE_INDEX_NAME"])
    return _pinecone_index


def _get_embeddings():
    global _embeddings
    if _embeddings is None:
        from langchain_openai import OpenAIEmbeddings

        _embeddings = OpenAIEmbeddings(model=rag_retrieval.EMBEDDING_MODEL)
    return _embeddings


def retrieve_context(state: ChatState) -> dict:
    """Node: embed the new BRD's key sections, query Pinecone, and metadata-join the matched TRDs."""
    try:
        index = _get_pinecone_index()
        embeddings = _get_embeddings()
        examples = rag_retrieval.retrieve_context_for_brd(index, embeddings, state["doc_id"], state["doc_text"])
    except Exception:
        logger.warning("RAG retrieval failed, continuing with empty context (cold-start mode)", exc_info=True)
        examples = []
    return {"retrieved_examples": examples}


def route_after_guardrails(state: ChatState) -> Literal["retrieve_context", "respond"]:
    return "retrieve_context" if state["validation_result"]["is_valid"] else "respond"


ARTIFACT_TITLES = [
    ("Planning", "planning"),
    ("Scheduling", "scheduling"),
    ("Architecture", "architecture"),
    ("Proof of Concept", "poc"),
    ("Tech Stack", "techstack"),
]


def _guardrails_fail_reply(validation: dict) -> str:
    missing = ", ".join(validation["missing_sections"])
    reply = (
        f"'{validation['doc_id']}' failed guardrails validation. "
        f"Missing section(s): {missing}. Please add these sections and upload again."
    )

    if os.getenv("OPENAI_API_KEY"):
        try:
            from langchain_openai import ChatOpenAI

            llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
            prompt = (
                "You are the Guardrails and Safety agent for a BRD intake chatbot. "
                "Given this JSON validation result, write a short 2-3 sentence message to the "
                "business user stating whether their BRD passed, and if not, exactly which "
                "sections listed in 'missing_sections' to add. Do not mention any section not "
                "listed in the JSON.\n\n"
                f"{json.dumps(validation)}"
            )
            llm_reply = llm.invoke(prompt).content
            if llm_reply:
                reply = llm_reply
        except Exception:
            logger.warning("LLM phrasing failed, falling back to templated reply", exc_info=True)

    return reply


def _orchestration_summary_reply(final_report: dict) -> str:
    critic = final_report.get("critic_review", {})
    lines = [
        f"Orchestration complete for '{final_report['doc_id']}'. Overall quality: {critic.get('overall_badge', 'N/A')}.",
        critic.get("overall_feedback", ""),
        "",
    ]
    for title, key in ARTIFACT_TITLES:
        review = critic.get(key, {})
        lines.append(f"- {title}: {review.get('badge', 'N/A')}")

    stem = final_report["doc_id"].rsplit(".", 1)[0]
    lines.append("")
    lines.append(f"Report exported to: {EXPORTS_DIR / f'{stem}_report.md'}")
    return "\n".join(lines)


def respond(state: ChatState) -> dict:
    """Node: turn either the guardrails failure or the completed orchestration into a chat reply."""
    validation = state["validation_result"]

    if not validation["is_valid"]:
        reply = _guardrails_fail_reply(validation)
    else:
        final_report = state.get("final_report")
        reply = (
            _orchestration_summary_reply(final_report)
            if final_report
            else f"'{validation['doc_id']}' passed guardrails validation."
        )

    return {"messages": [AIMessage(content=reply)]}


def build_graph():
    graph_builder = StateGraph(ChatState)

    graph_builder.add_node("guardrails_and_safety_agent", guardrails_and_safety_agent)
    graph_builder.add_node("retrieve_context", retrieve_context)
    graph_builder.add_node("planning_agent", planning_agent)
    graph_builder.add_node("scheduling_agent", scheduling_agent)
    graph_builder.add_node("architecture_agent", architecture_agent)
    graph_builder.add_node("poc_agent", poc_agent)
    graph_builder.add_node("techstack_agent", techstack_agent)
    graph_builder.add_node("critic_agent", critic_agent)
    graph_builder.add_node("finalize", finalize)
    graph_builder.add_node("respond", respond)

    graph_builder.add_edge(START, "guardrails_and_safety_agent")
    graph_builder.add_conditional_edges(
        "guardrails_and_safety_agent",
        route_after_guardrails,
        {"retrieve_context": "retrieve_context", "respond": "respond"},
    )

    for producer_node in ("planning_agent", "scheduling_agent", "architecture_agent", "poc_agent", "techstack_agent"):
        graph_builder.add_edge("retrieve_context", producer_node)
        graph_builder.add_edge(producer_node, "critic_agent")

    graph_builder.add_edge("critic_agent", "finalize")
    graph_builder.add_edge("finalize", "respond")
    graph_builder.add_edge("respond", END)

    return graph_builder.compile()
