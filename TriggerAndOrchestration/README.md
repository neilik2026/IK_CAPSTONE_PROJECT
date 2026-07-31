# TriggerAndOrchestration

BRD intake chatbot: a Guardrails and Safety check, followed — if and only if that check
passes — by a RAG-grounded multi-agent orchestration that turns a validated BRD into a
decision-ready, cited project plan.

## Pipeline

```
                upload BRD
                    │
                    ▼
        guardrails_and_safety_agent          (deterministic: are all 13 required
                    │                          BRD sections present?)
        ┌───────────┴───────────┐
        │ fail                  │ pass
        ▼                       ▼
     respond              retrieve_context     (embeds BRD key sections, queries
        │                       │                Pinecone brd_namespace, joins each
        │         ┌─────────────┼─────────────┬─────────────┐   match to its TRD via
        │         ▼             ▼             ▼             ▼   linked_doc_id)
        │   planning_agent scheduling_agent architecture_agent poc_agent techstack_agent
        │         └─────────────┴─────────────┴─────────────┘
        │                       ▼
        │                 critic_agent          (Green/Amber/Red per artifact +
        │                       │                 overall; ungrounded artifacts
        │                       ▼                 capped at Amber)
        │                  finalize             (validates FinalReport, auto-exports
        │                       │                 Markdown)
        └───────────────────────┴──► respond
                                          │
                                          ▼
                                   chat reply (CLI/GUI)
```

Guardrails failing short-circuits straight to `respond` — orchestration never runs, no
LLM/Pinecone calls beyond the (optional) guardrails-failure rephrase.

## Files

| File | Role |
|---|---|
| `guardrails_safety_agent.py` | Deterministic check: do all 13 required BRD sections exist (by heading, fuzzy-matched)? Logs a structured JSON pass/fail result. |
| `rag_retrieval.py` | Embeds the new BRD's key sections, queries Pinecone `brd_namespace` (relaxing domain/regulatory filters if that yields nothing), and follows each match's `linked_doc_id` to fetch its paired TRD from `trd_namespace` — the few-shot context for every producer agent. |
| `agent_schemas.py` | Pydantic output contracts for all 5 producer agents, `CriticReview`, and `FinalReport`. |
| `producer_agents.py` | The 5 parallel agents — Planning, Scheduling, Architecture, PoC, Tech Stack. Each uses `ChatOpenAI(...).with_structured_output(...)`, re-validates its own citations in code, and degrades to an ungrounded fallback (instead of raising) if the LLM call fails. |
| `critic_agent.py` | Reviews all 5 outputs together, assigns Green/Amber/Red badges (any ungrounded artifact is capped at Amber), and `finalize` builds/validates the `FinalReport` and auto-exports it to Markdown. |
| `export_tools.py` | `export_markdown` (auto, on every passing run), `export_pdf` (fpdf2), `export_jira_stub` (Jira Cloud bulk-import JSON shape — writes a file, no live API call). |
| `brd_intake_graph.py` | Wires all of the above into one LangGraph `StateGraph` (`ChatState`, `build_graph()`). |
| `chatbot.py` | CLI front end. |
| `app_gui.py` | Streamlit front end. |
| `exports/` | Generated artifacts (Markdown/PDF/Jira JSON) — one auto-Markdown export per passing run, plus whatever's exported on demand. |
| `Input/` | Ad-hoc local folder for staging BRDs you want to test-upload; not read by any code — just a convenient drop location. |

## Running it

**CLI:**
```
python chatbot.py
```
Type a path to a BRD `.md` file (or just its filename if it's one of the samples in
`../Knowledgebase/RAG_Input/`). After a passing run, `export markdown` / `export pdf` /
`export jira` re-export the last report. `exit` to quit.

**GUI:**
```
streamlit run app_gui.py
```
Upload a `.md` file or pick a sample from the sidebar, click **Validate**. On a guardrails
pass you'll get an overall quality banner, an expander per agent (fields + citations + that
artifact's critic feedback), and three download buttons.

Both front ends drive the same compiled graph in `brd_intake_graph.py` — there's no
divergent logic between them.

## Required environment variables (`.env` at the project root)
- `PINECONE_API_KEY`, `PINECONE_INDEX_NAME` — must point at the index built by
  `../Knowledgebase/ingest_brd_trd_to_pinecone.py`.
- `OPENAI_API_KEY` — used for embeddings and every agent's `ChatOpenAI` call. If unset, the
  guardrails-failure reply falls back to a plain template, but orchestration (which needs
  structured LLM output) will not run.

## Output contract

Every producer agent returns its Pydantic schema fields plus two agent-computed fields:
`citations` (filtered in code down to only the reference `doc_id`s actually retrieved — the
model's own claims aren't trusted) and `grounded` (`True` iff `citations` is non-empty after
filtering). The Critic Agent's hard rule: `grounded=False` caps that artifact at Amber
regardless of how well-written it reads. `finalize` assembles everything into a single
`FinalReport` (Pydantic-validated at that handoff, not just dict-merged) before export.

## A note on this machine's Python environment

This project has ended up with multiple independent Python installs (a project `.venv`, a
global `C:\Python314`, and the **Microsoft Store Python 3.13** interpreter that the terminal
actually runs scripts with:
`C:\Users\shanb\AppData\Local\Microsoft\WindowsApps\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\python.exe`).
If you hit a `ModuleNotFoundError` for something that's clearly already been pip-installed,
it's almost certainly because it was installed into the wrong one of these — install directly
against the Store Python path above (`<path> -m pip install <package>`), not just `pip
install`.
