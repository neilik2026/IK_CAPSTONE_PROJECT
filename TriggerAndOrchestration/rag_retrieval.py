"""RAG retrieval for the multi-agent orchestration pipeline.

Given a newly uploaded (guardrails-passed) BRD, this:
  1. Embeds the BRD's key sections (business problem, objectives, requirements,
     constraints, scope) into one query vector.
  2. Queries `brd_namespace` for similar past BRDs, filtered by domain/regulatory
     metadata when available, relaxing the filter if that yields nothing.
  3. For each matched BRD, fetches its full chunk set (by deterministic chunk-id
     prefix, not a similarity top_k) and follows its `linked_doc_id` metadata to
     fetch the paired TRD's full chunk set from `trd_namespace` — the metadata join.

Reuses the ingestion pipeline's constants/helpers instead of redefining them.
"""

import sys
from pathlib import Path
from typing import List, Optional

sys.path.insert(0, str(Path(__file__).parent.parent / "Knowledgebase"))

from ingest_brd_trd_to_pinecone import (  # noqa: E402
    BRD_NAMESPACE,
    DOMAIN_KEYWORDS,
    EMBEDDING_MODEL,
    TRD_NAMESPACE,
    split_into_sections,
)

from agent_schemas import RetrievedExample  # noqa: E402
from guardrails_safety_agent import REQUIRED_SECTIONS  # noqa: E402

KEY_SECTION_NAMES = {
    "Business Problem / Opportunity",
    "Business Objectives",
    "Business Requirements",
    "Constraints",
    "Scope",
}
KEY_SECTION_KEYWORDS = [kw for name, kw in REQUIRED_SECTIONS if name in KEY_SECTION_NAMES]

MAX_QUERY_CHARS = 6000
TOP_K_CHUNKS = 20
TOP_K_DOCS = 3
FULL_DOC_FETCH_BATCH = 100


def infer_domain_from_text(text: str) -> str:
    """Guess domain from document body text (uploaded files won't follow the BRD_NN_Name.md convention)."""
    lower = text.lower()
    for keyword, domain in DOMAIN_KEYWORDS.items():
        if keyword in lower:
            return domain
    return "unknown"


def select_key_section_text(doc_text: str) -> str:
    """Pull the sections most representative of a BRD's substance for the similarity query."""
    sections = split_into_sections(doc_text)
    matched = []
    for section in sections:
        heading_lower = section["heading"].lower()
        if any(any(kw in heading_lower for kw in kws) for kws in KEY_SECTION_KEYWORDS):
            matched.append(section["content"])

    if len(matched) < 2:
        return doc_text[:MAX_QUERY_CHARS]

    return "\n\n".join(matched)[:MAX_QUERY_CHARS]


def embed_query(embeddings, text: str) -> List[float]:
    return embeddings.embed_query(text)


def _run_query(index, namespace: str, vector: List[float], top_k: int, filter_: Optional[dict]):
    kwargs = {"namespace": namespace, "vector": vector, "top_k": top_k, "include_metadata": True}
    if filter_:
        kwargs["filter"] = filter_
    return index.query(**kwargs).matches


def query_with_relaxation(
    index,
    query_vector: List[float],
    exclude_doc_id: str,
    domain: str,
    regulatory_context: List[str],
    top_k: int = TOP_K_CHUNKS,
):
    """Query brd_namespace, progressively dropping filters until something matches."""
    base_filter = {"doc_id": {"$ne": exclude_doc_id}}

    tiers = []
    strict_filter = dict(base_filter)
    if domain != "unknown":
        strict_filter["domain"] = {"$eq": domain}
    if regulatory_context:
        strict_filter["regulatory_context"] = {"$in": regulatory_context}
    if len(strict_filter) > len(base_filter):
        tiers.append(strict_filter)

    if domain != "unknown":
        domain_only_filter = {**base_filter, "domain": {"$eq": domain}}
        tiers.append(domain_only_filter)

    tiers.append(base_filter)

    for filter_ in tiers:
        matches = _run_query(index, BRD_NAMESPACE, query_vector, top_k, filter_)
        if matches:
            return matches

    return []


def rank_top_doc_ids(matches, top_k: int = TOP_K_DOCS) -> List[str]:
    best_score_by_doc: dict = {}
    for match in matches:
        doc_id = match.metadata.get("doc_id")
        if doc_id is None:
            continue
        if doc_id not in best_score_by_doc or match.score > best_score_by_doc[doc_id]:
            best_score_by_doc[doc_id] = match.score

    ranked = sorted(best_score_by_doc.items(), key=lambda kv: kv[1], reverse=True)
    return [doc_id for doc_id, _ in ranked[:top_k]]


def fetch_full_doc(index, namespace: str, doc_id_filename: str):
    """Fetch every chunk of a document by its deterministic chunk-id prefix and reconstruct its text."""
    stem = Path(doc_id_filename).stem
    ids: List[str] = []
    for batch in index.list(prefix=f"{stem}__", namespace=namespace):
        ids.extend(item.id for item in batch.vectors)

    if not ids:
        return "", {}

    vectors: dict = {}
    for i in range(0, len(ids), FULL_DOC_FETCH_BATCH):
        batch_ids = ids[i : i + FULL_DOC_FETCH_BATCH]
        fetched = index.fetch(ids=batch_ids, namespace=namespace)
        vectors.update(fetched.vectors)

    ordered = sorted(
        vectors.values(),
        key=lambda v: (v.metadata.get("section_order", 0), v.metadata.get("chunk_part", 0)),
    )
    text = "\n\n".join(v.metadata.get("text", "") for v in ordered)
    metadata = ordered[0].metadata if ordered else {}
    return text, metadata


def retrieve_context_for_brd(index, embeddings, doc_id: str, doc_text: str, top_k_docs: int = TOP_K_DOCS) -> List[dict]:
    """Top-level entry point: embed -> query with relaxation -> rank -> per-doc fetch -> metadata join to TRD."""
    domain = infer_domain_from_text(doc_text)
    query_text = select_key_section_text(doc_text)
    query_vector = embed_query(embeddings, query_text)

    # Regulatory context of the new BRD isn't known yet at this stage (guardrails only checks
    # section completeness), so the relaxation cascade starts from domain-only filtering.
    matches = query_with_relaxation(index, query_vector, exclude_doc_id=doc_id, domain=domain, regulatory_context=[])
    top_doc_ids = rank_top_doc_ids(matches, top_k=top_k_docs)

    scores_by_doc = {}
    for match in matches:
        d = match.metadata.get("doc_id")
        if d and (d not in scores_by_doc or match.score > scores_by_doc[d]):
            scores_by_doc[d] = match.score

    examples: List[RetrievedExample] = []
    for brd_doc_id in top_doc_ids:
        brd_text, brd_meta = fetch_full_doc(index, BRD_NAMESPACE, brd_doc_id)
        if not brd_text:
            continue

        linked_doc_id = brd_meta.get("linked_doc_id", "")
        trd_text, trd_meta = fetch_full_doc(index, TRD_NAMESPACE, linked_doc_id) if linked_doc_id else ("", {})

        examples.append(
            RetrievedExample(
                brd_doc_id=brd_doc_id,
                trd_doc_id=linked_doc_id,
                domain=brd_meta.get("domain", "unknown"),
                regulatory_context=brd_meta.get("regulatory_context", []),
                budget_tier=brd_meta.get("budget_tier", "unknown"),
                timeline_weeks=trd_meta.get("timeline_weeks") if trd_meta else brd_meta.get("timeline_weeks"),
                primary_tech=trd_meta.get("primary_tech", []),
                brd_text=brd_text,
                trd_text=trd_text,
                score=scores_by_doc.get(brd_doc_id, 0.0),
            )
        )

    return [example.model_dump() for example in examples]
