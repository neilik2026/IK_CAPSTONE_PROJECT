import json
import logging
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Tuple

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

HEADING_RE = re.compile(r"^#{1,6}\s+(.*)$", re.MULTILINE)
LEADING_NUMBER_RE = re.compile(r"^\d+[\.\)]\s*")

# Canonical BRD section name -> keywords that identify it in a heading (case-insensitive substring match).
REQUIRED_SECTIONS: List[Tuple[str, List[str]]] = [
    ("Executive Summary", ["executive summary"]),
    ("Business Objectives", ["business objectives"]),
    ("Business Problem / Opportunity", ["business problem", "business opportunity"]),
    ("Scope", ["scope"]),
    ("Stakeholders", ["stakeholders"]),
    ("Success Metrics", ["success metrics", "kpi"]),
    ("Business Requirements", ["business requirements"]),
    ("Assumptions", ["assumptions"]),
    ("Constraints", ["constraints"]),
    ("Risks", ["risks"]),
    ("Budget Estimate", ["budget estimate", "budget"]),
    ("Timeline", ["timeline"]),
    ("Approval", ["approval"]),
]


@dataclass
class BrdValidationResult:
    doc_id: str
    is_valid: bool
    present_sections: List[str]
    missing_sections: List[str]


def extract_headings(text: str) -> List[str]:
    """Pull every markdown heading out of a document, stripping leading numbering like '1.' or '1)'."""
    headings = []
    for raw in HEADING_RE.findall(text):
        heading = LEADING_NUMBER_RE.sub("", raw.strip())
        headings.append(heading.strip())
    return headings


def validate_brd_text(doc_id: str, text: str) -> BrdValidationResult:
    """Check that BRD markdown text contains all required sections, by heading."""
    headings_lower = [h.lower() for h in extract_headings(text)]

    present: List[str] = []
    missing: List[str] = []
    for canonical, keywords in REQUIRED_SECTIONS:
        found = any(keyword in heading for heading in headings_lower for keyword in keywords)
        (present if found else missing).append(canonical)

    return BrdValidationResult(
        doc_id=doc_id,
        is_valid=not missing,
        present_sections=present,
        missing_sections=missing,
    )


def validate_brd_sections(file_path: str) -> BrdValidationResult:
    """Check that a BRD markdown file contains all required sections, by heading."""
    path = Path(file_path)
    return validate_brd_text(path.name, path.read_text(encoding="utf-8"))


def log_validation_result(result: BrdValidationResult) -> None:
    """Log the guardrails check as a structured JSON message (error level on failure)."""
    payload = {
        "agent": "guardrails_and_safety_agent",
        "event": "brd_section_validation",
        "doc_id": result.doc_id,
        "status": "pass" if result.is_valid else "fail",
        "present_sections": result.present_sections,
        "missing_sections": result.missing_sections,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    if result.is_valid:
        logger.info(json.dumps(payload))
    else:
        logger.error(json.dumps(payload))


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("Usage: python guardrails_safety_agent.py <path-to-brd.md>")

    validation = validate_brd_sections(sys.argv[1])
    log_validation_result(validation)
    print(json.dumps(asdict(validation), indent=2))
