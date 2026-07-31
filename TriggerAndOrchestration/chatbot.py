"""BRD intake chatbot (CLI).

The user "uploads" a BRD document by giving its file path in the chat. That triggers the
Guardrails and Safety agent; if and only if it passes, a multi-agent orchestration system
(Planning/Scheduling/Architecture/PoC/Tech Stack agents + Critic Agent, all RAG-grounded via
Pinecone) runs and produces a decision-ready, cited artifact bundle (see brd_intake_graph.py).

After a passing run, use `export markdown|pdf|jira` to (re-)export the last report.

For a GUI with a file-picker/uploader, see app_gui.py (Streamlit).
"""

from pathlib import Path

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage

import export_tools
from brd_intake_graph import ChatState, build_graph
from critic_agent import EXPORTS_DIR

load_dotenv()

RAG_INPUT_DIR = Path(__file__).parent.parent / "Knowledgebase" / "RAG_Input"

EXPORT_COMMANDS = {
    "export markdown": export_tools.export_markdown,
    "export pdf": export_tools.export_pdf,
    "export jira": export_tools.export_jira_stub,
}


def resolve_upload_path(user_input: str) -> Path:
    """Resolve what the user typed to a file, falling back to Knowledgebase/RAG_Input for convenience."""
    candidate = Path(user_input)
    if candidate.exists():
        return candidate

    fallback = RAG_INPUT_DIR / user_input
    if fallback.exists():
        return fallback

    return candidate


def new_state() -> ChatState:
    return {
        "messages": [],
        "doc_id": "",
        "doc_text": "",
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


def run_chat_loop() -> None:
    graph = build_graph()
    state = new_state()
    last_final_report: dict = {}

    print("BRD Intake Chatbot (Guardrails and Safety agent -> multi-agent orchestration)")
    print("Upload a BRD by typing the path to its .md file.")
    print("After a passing run: 'export markdown' | 'export pdf' | 'export jira'. Type 'exit' to quit.\n")

    while True:
        user_input = input("You: ").strip()
        if not user_input:
            continue
        if user_input.lower() in {"exit", "quit"}:
            print("Bot: Goodbye.")
            break

        command = EXPORT_COMMANDS.get(user_input.lower())
        if command:
            if not last_final_report:
                print("Bot: No completed orchestration run to export yet — upload and validate a BRD first.")
                continue
            output_path = command(last_final_report, EXPORTS_DIR)
            print(f"Bot: Exported to {output_path}")
            continue

        file_path = resolve_upload_path(user_input)
        if not file_path.exists():
            print(f"Bot: I couldn't find a file at '{user_input}'. Please provide a valid path to a BRD .md file.")
            continue

        state["doc_id"] = file_path.name
        state["doc_text"] = file_path.read_text(encoding="utf-8")
        state["messages"] = state["messages"] + [HumanMessage(content=f"Please validate {file_path}")]

        state = graph.invoke(state)
        if state.get("final_report"):
            last_final_report = state["final_report"]

        print(f"Bot: {state['messages'][-1].content}")


if __name__ == "__main__":
    run_chat_loop()
