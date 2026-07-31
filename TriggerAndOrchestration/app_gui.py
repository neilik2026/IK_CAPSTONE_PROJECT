"""BRD intake chatbot (Streamlit GUI).

Run with:
    streamlit run app_gui.py

Lets the user either upload a BRD .md file or pick one of the sample documents from
Knowledgebase/RAG_Input, then runs it through the same LangGraph pipeline as the CLI
chatbot (brd_intake_graph.py): the Guardrails and Safety agent checks required sections,
and if and only if that passes, a RAG-grounded multi-agent orchestration (Planning /
Scheduling / Architecture / PoC / Tech Stack + Critic Agent) produces a decision-ready,
cited artifact bundle with Green/Amber/Red quality badges.
"""

import sys
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage

sys.path.insert(0, str(Path(__file__).parent))  # so `streamlit run` finds sibling modules
import export_tools  # noqa: E402
from brd_intake_graph import ChatState, build_graph  # noqa: E402
from critic_agent import EXPORTS_DIR  # noqa: E402

load_dotenv()

RAG_INPUT_DIR = Path(__file__).parent.parent / "Knowledgebase" / "RAG_Input"

ARTIFACT_SECTIONS = [
    ("Planning", "planning_output", "planning"),
    ("Scheduling", "scheduling_output", "scheduling"),
    ("Architecture", "architecture_output", "architecture"),
    ("Proof of Concept", "poc_output", "poc"),
    ("Tech Stack", "techstack_output", "techstack"),
]

st.set_page_config(page_title="BRD Intake Chatbot")
st.title("BRD Intake Chatbot")
st.caption("Guardrails and Safety agent, then a RAG-grounded multi-agent orchestration on pass.")

if "graph" not in st.session_state:
    st.session_state.graph = build_graph()
if "messages" not in st.session_state:
    st.session_state.messages = []
if "last_validation" not in st.session_state:
    st.session_state.last_validation = None
if "last_final_report" not in st.session_state:
    st.session_state.last_final_report = None

with st.sidebar:
    st.header("Upload a BRD")
    uploaded_file = st.file_uploader("Choose a .md file", type=["md"])

    sample_files = sorted(p.name for p in RAG_INPUT_DIR.glob("BRD_*.md")) if RAG_INPUT_DIR.exists() else []
    sample_choice = st.selectbox("...or pick a sample document", ["-- none --"] + sample_files)

    validate_clicked = st.button("Validate", type="primary")

if validate_clicked:
    if uploaded_file is not None:
        doc_id = uploaded_file.name
        doc_text = uploaded_file.getvalue().decode("utf-8")
    elif sample_choice != "-- none --":
        doc_id = sample_choice
        doc_text = (RAG_INPUT_DIR / sample_choice).read_text(encoding="utf-8")
    else:
        st.warning("Upload a .md file or pick a sample document first.")
        st.stop()

    state: ChatState = {
        "messages": st.session_state.messages + [HumanMessage(content=f"Please validate {doc_id}")],
        "doc_id": doc_id,
        "doc_text": doc_text,
        "validation_result": {},
        "retrieved_examples": [],
        "planning_output": {},
        "scheduling_output": {},
        "architecture_output": {},
        "poc_output": {},
        "techstack_output": {},
        "critic_review": {},
        "final_report": {},
    }
    with st.spinner("Running guardrails, then orchestration if it passes..."):
        result_state = st.session_state.graph.invoke(state)

    st.session_state.messages = result_state["messages"]
    st.session_state.last_validation = result_state["validation_result"]
    st.session_state.last_final_report = result_state.get("final_report")
    st.rerun()

for message in st.session_state.messages:
    role = "user" if isinstance(message, HumanMessage) else "assistant"
    with st.chat_message(role):
        st.write(message.content)

validation = st.session_state.last_validation
if validation:
    if validation["is_valid"]:
        st.success(f"Guardrails PASS — '{validation['doc_id']}' has all {len(validation['present_sections'])} required sections.")
    else:
        st.error(f"Guardrails FAIL — '{validation['doc_id']}' is missing: {', '.join(validation['missing_sections'])}")
    with st.expander("Guardrails validation details (JSON)"):
        st.json(validation)

final_report = st.session_state.last_final_report
if final_report:
    critic = final_report.get("critic_review", {})
    overall_badge = critic.get("overall_badge", "N/A")
    badge_banner = {"Green": st.success, "Amber": st.warning, "Red": st.error}.get(overall_badge, st.info)
    badge_banner(f"Overall orchestration quality: {overall_badge} — {critic.get('overall_feedback', '')}")

    for title, output_key, critic_key in ARTIFACT_SECTIONS:
        output = final_report.get(output_key, {})
        review = critic.get(critic_key, {})
        with st.expander(f"{title} — {review.get('badge', 'N/A')}"):
            st.write(review.get("feedback", ""))
            st.write(f"Citations: {', '.join(output.get('citations', [])) or 'none'}")
            st.json(output)

    sources = final_report.get("retrieved_sources", [])
    if sources:
        with st.expander("Reference projects used"):
            for src in sources:
                st.write(f"- {src['brd_doc_id']} / {src['trd_doc_id']} (domain={src['domain']}, score={src['score']:.3f})")

    st.subheader("Export")
    col1, col2, col3 = st.columns(3)
    with col1:
        md_path = export_tools.export_markdown(final_report, EXPORTS_DIR)
        st.download_button("Download Markdown", md_path.read_bytes(), file_name=md_path.name)
    with col2:
        pdf_path = export_tools.export_pdf(final_report, EXPORTS_DIR)
        st.download_button("Download PDF", pdf_path.read_bytes(), file_name=pdf_path.name)
    with col3:
        jira_path = export_tools.export_jira_stub(final_report, EXPORTS_DIR)
        st.download_button("Download Jira import (stub)", jira_path.read_bytes(), file_name=jira_path.name)
