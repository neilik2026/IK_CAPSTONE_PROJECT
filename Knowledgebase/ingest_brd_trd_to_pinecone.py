import logging
import os
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pinecone import Pinecone, ServerlessSpec

from brd_trd_knowledgebase import DocumentPair, pair_brd_trd_documents

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

INPUT_DIR = Path(__file__).parent / "RAG_Input"

EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_DIMENSION = 1536

MAX_SECTION_CHARS = 1800
SECTION_CHUNK_OVERLAP = 150

BRD_NAMESPACE = "brd_namespace"
TRD_NAMESPACE = "trd_namespace"

# --- reference vocabularies used to derive metadata from document text -----

DOMAIN_KEYWORDS = {
    "ecommerce": "ecommerce",
    "loan": "banking",
    "credit": "banking",
    "patient": "healthcare",
    "shipment": "logistics",
    "tracking": "logistics",
}

REGULATION_PATTERNS = {
    r"GDPR": "GDPR",
    r"CCPA": "CCPA",
    r"HIPAA": "HIPAA",
    r"PCI[- ]DSS": "PCI-DSS",
    r"\bSOX\b": "SOX",
    r"GLBA": "GLBA",
    r"FCRA": "FCRA",
    r"ECOA": "ECOA",
    r"SOC ?2": "SOC2",
    r"CAN-SPAM": "CAN-SPAM",
    r"TCPA": "TCPA",
    r"\bADA\b": "ADA",
}

ON_PREM_HINTS = re.compile(r"on[- ]prem(?:ises)?|private cloud", re.IGNORECASE)
PUBLIC_CLOUD_HINTS = re.compile(
    r"\b(AWS|Amazon Web Services|Azure|GCP|Google Cloud|Kubernetes|EKS|AKS|GKE|"
    r"SageMaker|CloudFront|Fargate|serverless)\b",
    re.IGNORECASE,
)

TECH_VOCAB = {
    "kafka": "kafka", "flink": "flink", "spring boot": "spring_boot", "java": "java",
    "python": "python", "fastapi": "fastapi", "triton": "triton", "tensorflow": "tensorflow",
    "lightgbm": "lightgbm", "xgboost": "xgboost", "redis": "redis", "feast": "feast",
    "airflow": "airflow", "sagemaker": "sagemaker", "mlflow": "mlflow", "drools": "drools",
    "kubernetes": "kubernetes", "eks": "eks", "helm": "helm", "istio": "istio", "kong": "kong",
    "jenkins": "jenkins", "argocd": "argocd", "prometheus": "prometheus", "grafana": "grafana",
    "datadog": "datadog", "cloudfront": "cloudfront", "postgresql": "postgresql",
    "oracle": "oracle", "openshift": "openshift", "vmware": "vmware", "gitlab": "gitlab",
    "nexus": "nexus", "spark": "spark", "hadoop": "hadoop", "fhir": "fhir", "hl7": "hl7",
    "twilio": "twilio", "sendgrid": "sendgrid", "ecs fargate": "ecs_fargate", "aws": "aws",
    "dynamodb": "dynamodb", "docker": "docker", "elasticsearch": "elasticsearch",
    "snowflake": "snowflake", "databricks": "databricks",
}

SECTION_ALIASES = {
    "business problem / opportunity": "business_problem_opportunity",
    "success metrics / kpis": "success_metrics_kpis",
    "timeline (high-level)": "timeline",
    "high-level architecture": "architecture",
    "proof of concept (poc) scope": "poc_scope",
    "apis & data contracts": "apis_data_contracts",
    "architecture decision records (key decisions)": "architecture_decision_records",
    "schedule & milestones": "schedule_milestones",
    "risks & technical mitigations": "risks_technical_mitigations",
    "team & resource allocation": "team_resource_allocation",
    "data & compliance architecture": "data_compliance_architecture",
    "compliance & security architecture": "compliance_security_architecture",
}

NUMBERED_HEADING_RE = re.compile(r"^##\s*(\d+)\.\s*(.+?)\s*$", re.MULTILINE)
BUDGET_TOTAL_RE = re.compile(r"Total[^$\n]*\$([\d,]+)", re.IGNORECASE)
BUDGET_ANY_RE = re.compile(r"\$([\d,]{5,})")
TIMELINE_TOTAL_RE = re.compile(r"Total\**\s*\|\s*\**~?\s*(\d+)\s*weeks", re.IGNORECASE)
TIMELINE_ANY_WEEKS_RE = re.compile(r"(\d+)\s*weeks", re.IGNORECASE)


@dataclass
class PairMetadata:
    domain: str
    regulatory_context: List[str]
    deployment_model: str
    budget_tier: str
    timeline_weeks: Optional[int]
    primary_tech: List[str]  # derived from the TRD; only attached to TRD chunks


def slugify_section(heading: str) -> str:
    """Turn a section heading into a metadata-friendly slug, e.g. 'Business Requirements' -> 'business_requirements'."""
    key = heading.strip().lower()
    if key in SECTION_ALIASES:
        return SECTION_ALIASES[key]
    slug = re.sub(r"[^a-z0-9]+", "_", key)
    return slug.strip("_") or "section"


def split_into_sections(text: str) -> List[dict]:
    """Split a BRD/TRD markdown file into its numbered '## N. Heading' sections.

    Everything before the first numbered heading (title, doc metadata table, project line)
    is kept together as an 'Overview' section at order 0.
    """
    matches = list(NUMBERED_HEADING_RE.finditer(text))
    sections = []

    overview_end = matches[0].start() if matches else len(text)
    overview_content = text[:overview_end].strip()
    if overview_content:
        sections.append({"order": 0, "heading": "Overview", "content": overview_content})

    for i, match in enumerate(matches):
        number = int(match.group(1))
        heading = match.group(2).strip()
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[start:end].strip()
        sections.append({
            "order": number,
            "heading": heading,
            "content": f"## {number}. {heading}\n\n{body}".strip(),
        })

    return sections


def infer_domain(doc_id: str) -> str:
    lower = doc_id.lower()
    for keyword, domain in DOMAIN_KEYWORDS.items():
        if keyword in lower:
            return domain
    return "unknown"


def extract_regulatory_context(text: str) -> List[str]:
    found: List[str] = []
    for pattern, canonical in REGULATION_PATTERNS.items():
        if re.search(pattern, text, re.IGNORECASE) and canonical not in found:
            found.append(canonical)
    return found


def infer_deployment_model(text: str) -> str:
    has_on_prem = bool(ON_PREM_HINTS.search(text))
    has_cloud = bool(PUBLIC_CLOUD_HINTS.search(text))
    if has_on_prem and has_cloud:
        return "hybrid"
    if has_on_prem:
        return "on_prem"
    return "cloud"


def extract_budget_tier(brd_text: str) -> str:
    match = BUDGET_TOTAL_RE.search(brd_text) or BUDGET_ANY_RE.search(brd_text)
    if not match:
        return "unknown"
    amount = int(match.group(1).replace(",", ""))
    if amount < 500_000:
        return "small"
    if amount <= 1_000_000:
        return "medium"
    return "large"


def extract_timeline_weeks(trd_text: str, brd_text: str) -> Optional[int]:
    match = TIMELINE_TOTAL_RE.search(trd_text)
    if match:
        return int(match.group(1))

    timeline_section = re.search(
        r"## \d+\.\s*Timeline.*?(?=\n## |\Z)", brd_text, re.DOTALL | re.IGNORECASE
    )
    if timeline_section:
        weeks = [int(w) for w in TIMELINE_ANY_WEEKS_RE.findall(timeline_section.group(0))]
        if weeks:
            return sum(weeks)

    return None


def extract_primary_tech(trd_text: str) -> List[str]:
    tech_section = re.search(
        r"## \d+\.\s*Technology Stack.*?(?=\n## |\Z)", trd_text, re.DOTALL | re.IGNORECASE
    )
    scope_text = (tech_section.group(0) if tech_section else trd_text).lower()

    found: List[str] = []
    for keyword, tag in TECH_VOCAB.items():
        if keyword in scope_text and tag not in found:
            found.append(tag)
    return found


def build_pair_metadata(brd_text: str, trd_text: str, brd_doc_id: str) -> PairMetadata:
    combined_text = f"{brd_text}\n{trd_text}"
    return PairMetadata(
        domain=infer_domain(brd_doc_id),
        regulatory_context=extract_regulatory_context(combined_text),
        deployment_model=infer_deployment_model(combined_text),
        budget_tier=extract_budget_tier(brd_text),
        timeline_weeks=extract_timeline_weeks(trd_text, brd_text),
        primary_tech=extract_primary_tech(trd_text),
    )


def build_section_documents(
    file_path: Path,
    doc_type: str,
    linked_doc_id: str,
    pair_meta: PairMetadata,
    splitter: RecursiveCharacterTextSplitter,
) -> List[Document]:
    """Chunk one BRD or TRD file by section, attaching per-chunk metadata."""
    text = file_path.read_text(encoding="utf-8")
    documents: List[Document] = []

    for section in split_into_sections(text):
        metadata = {
            "doc_id": file_path.name,
            "doc_type": doc_type,
            "linked_doc_id": linked_doc_id,
            "domain": pair_meta.domain,
            "section": slugify_section(section["heading"]),
            "section_order": section["order"],
            "regulatory_context": pair_meta.regulatory_context,
            "deployment_model": pair_meta.deployment_model,
            "primary_tech": pair_meta.primary_tech if doc_type == "TRD" else [],
            "budget_tier": pair_meta.budget_tier,
            "timeline_weeks": pair_meta.timeline_weeks,
        }

        section_text = section["content"]
        if len(section_text) <= MAX_SECTION_CHARS:
            documents.append(Document(page_content=section_text, metadata=metadata))
            continue

        # Oversized sections are still one logical unit; split further but keep the
        # same section metadata so retrieval can still filter/group by section.
        sub_chunks = splitter.split_text(section_text)
        for idx, sub_chunk in enumerate(sub_chunks, start=1):
            documents.append(
                Document(
                    page_content=sub_chunk,
                    metadata={**metadata, "chunk_part": idx, "chunk_parts_total": len(sub_chunks)},
                )
            )

    return documents


def ensure_pinecone_index(index_name: str, dimension: int) -> None:
    pc = Pinecone(api_key=os.environ["PINECONE_API_KEY"])
    existing = {idx["name"] for idx in pc.list_indexes()}
    if index_name in existing:
        return

    logger.info("Pinecone index '%s' not found, creating it (dimension=%d)", index_name, dimension)
    pc.create_index(
        name=index_name,
        dimension=dimension,
        metric="cosine",
        spec=ServerlessSpec(cloud="aws", region="us-east-1"),
    )
    while not pc.describe_index(index_name).status["ready"]:
        time.sleep(1)


def embed_and_upsert(index, namespace: str, documents: List[Document], ids: List[str], embeddings: OpenAIEmbeddings) -> None:
    """Embed a batch of chunks and upsert them into one Pinecone namespace."""
    if not documents:
        return

    vectors = embeddings.embed_documents([doc.page_content for doc in documents])
    records = []
    for doc_id, vector, doc in zip(ids, vectors, documents):
        # Pinecone metadata cannot hold null values, so drop any unresolved fields (e.g. timeline_weeks).
        metadata = {key: value for key, value in doc.metadata.items() if value is not None}
        metadata["text"] = doc.page_content
        records.append({"id": doc_id, "values": vector, "metadata": metadata})

    index.upsert(vectors=records, namespace=namespace)


def ingest_pair(pair: DocumentPair, index, embeddings: OpenAIEmbeddings, splitter: RecursiveCharacterTextSplitter) -> None:
    brd_text = pair.brd_path.read_text(encoding="utf-8")
    trd_text = pair.trd_path.read_text(encoding="utf-8")
    pair_meta = build_pair_metadata(brd_text, trd_text, pair.brd_path.name)

    brd_docs = build_section_documents(pair.brd_path, "BRD", pair.trd_path.name, pair_meta, splitter)
    trd_docs = build_section_documents(pair.trd_path, "TRD", pair.brd_path.name, pair_meta, splitter)

    brd_ids = [f"{pair.brd_path.stem}__{i}" for i in range(len(brd_docs))]
    trd_ids = [f"{pair.trd_path.stem}__{i}" for i in range(len(trd_docs))]

    embed_and_upsert(index, BRD_NAMESPACE, brd_docs, brd_ids, embeddings)
    embed_and_upsert(index, TRD_NAMESPACE, trd_docs, trd_ids, embeddings)

    logger.info(
        "Embedded pair completed: BRD='%s' (%d chunks -> %s) <-> TRD='%s' (%d chunks -> %s)",
        pair.brd_path.name, len(brd_docs), BRD_NAMESPACE,
        pair.trd_path.name, len(trd_docs), TRD_NAMESPACE,
    )


def main() -> None:
    index_name = os.environ["PINECONE_INDEX_NAME"]
    ensure_pinecone_index(index_name, EMBEDDING_DIMENSION)

    pc = Pinecone(api_key=os.environ["PINECONE_API_KEY"])
    index = pc.Index(index_name)
    embeddings = OpenAIEmbeddings(model=EMBEDDING_MODEL)
    splitter = RecursiveCharacterTextSplitter(chunk_size=MAX_SECTION_CHARS, chunk_overlap=SECTION_CHUNK_OVERLAP)

    pairs = pair_brd_trd_documents(str(INPUT_DIR))
    if not pairs:
        logger.warning("No paired BRD/TRD documents found in %s", INPUT_DIR)
        return

    for pair in pairs:
        ingest_pair(pair, index, embeddings, splitter)

    logger.info("Ingestion complete: %d document pairs embedded into index '%s'", len(pairs), index_name)


if __name__ == "__main__":
    main()
