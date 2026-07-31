# Knowledgebase

RAG source corpus and ingestion pipeline for the project's Business Requirements Documents
(BRDs) and Technical Requirements Documents (TRDs). This is what grounds the multi-agent
orchestration system in `../TriggerAndOrchestration/`.

## Layout

```
Knowledgebase/
├── RAG_Input/                       BRD/TRD markdown source files
├── brd_trd_knowledgebase.py         Pairs BRD_NN_*.md with TRD_NN_*.md by number
└── ingest_brd_trd_to_pinecone.py    Chunks, embeds, and upserts pairs into Pinecone
```

## RAG_Input/

Each project is a matched pair of markdown files sharing a two-digit number, e.g.:

```
BRD_01_Ecommerce_Recommendation_Engine.md
TRD_01_Ecommerce_Recommendation_Engine.md
```

Every BRD follows the same 13-section structure (Executive Summary, Business Objectives,
Business Problem/Opportunity, Scope, Stakeholders, Success Metrics, Business Requirements,
Assumptions, Constraints, Risks, Budget Estimate, Timeline, Approval) — this is what the
Guardrails and Safety agent checks for. Every TRD follows a matching structure (Purpose,
Traceability to BRD, Architecture, Technology Stack, PoC Scope, Non-Functional Requirements,
a compliance/governance section, APIs & Data Contracts, ADRs, Schedule & Milestones, Risks,
Team & Resource Allocation).

Four pairs currently ship in the repo, one per domain: ecommerce (01), banking (02),
healthcare (03), logistics (04).

## brd_trd_knowledgebase.py

Scans `RAG_Input/` and pairs files by their shared number (`BRD_01_...` ↔ `TRD_01_...`),
logging a completed-pairing message for each match (and a warning for any unmatched file).

```
python brd_trd_knowledgebase.py
```

Exposes `pair_brd_trd_documents(input_dir) -> List[DocumentPair]`, reused by
`ingest_brd_trd_to_pinecone.py` and by `TriggerAndOrchestration/rag_retrieval.py`.

## ingest_brd_trd_to_pinecone.py

For each paired BRD/TRD:
1. Splits the document into chunks by its numbered `## N. Heading` sections
   (`split_into_sections`), sub-splitting only if a section is unusually long.
2. Derives metadata per chunk from the document content itself (not hardcoded):
   `domain` (ecommerce/banking/healthcare/logistics, from filename keywords),
   `regulatory_context` (GDPR/CCPA/HIPAA/PCI-DSS/SOX/FCRA/ECOA/etc., regex-detected),
   `deployment_model` (cloud/on_prem/hybrid), `budget_tier` (small/medium/large, from the
   BRD's dollar total), `timeline_weeks` (from the TRD's schedule total), `primary_tech`
   (TRD chunks only, from the Technology Stack section), plus `doc_id`, `doc_type`,
   `linked_doc_id` (the counterpart document's filename — this is the join key used later
   for BRD→TRD retrieval), `section`, and `section_order`.
3. Embeds each chunk (`text-embedding-3-small`) and upserts it into the Pinecone index named
   by `PINECONE_INDEX_NAME`, routing BRD chunks to the `brd_namespace` namespace and TRD
   chunks to `trd_namespace` (auto-creates the index, serverless/cosine, if missing).

```
python ingest_brd_trd_to_pinecone.py
```

### Required environment variables (`.env` at the project root)
- `PINECONE_API_KEY`
- `PINECONE_INDEX_NAME`
- `OPENAI_API_KEY`

### Adding a new pair
Drop `BRD_NN_YourProject.md` and `TRD_NN_YourProject.md` (same `NN`, same 13/12-section
structure as the existing pairs) into `RAG_Input/` and rerun the ingestion script. It's
additive — re-running upserts by deterministic chunk ID, so existing pairs aren't duplicated.

## Downstream consumer

`TriggerAndOrchestration/rag_retrieval.py` queries this index at runtime: it embeds a newly
uploaded BRD's key sections, searches `brd_namespace` for similar past BRDs (filtered by
domain/regulatory metadata when available), and follows each match's `linked_doc_id` to pull
its paired TRD from `trd_namespace` — the retrieved BRD/TRD pairs become few-shot context for
the Planning/Scheduling/Architecture/PoC/Tech Stack agents.
