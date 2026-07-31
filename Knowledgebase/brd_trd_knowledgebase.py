import logging
import re
from pathlib import Path
from typing import Dict, List, NamedTuple

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

BRD_TRD_PATTERN = re.compile(r"^(BRD|TRD)_(\d+)_.*\.md$", re.IGNORECASE)


class DocumentPair(NamedTuple):
    number: str
    brd_path: Path
    trd_path: Path


def find_documents(input_dir: str) -> Dict[str, Dict[str, Path]]:
    """Scan input_dir for BRD_/TRD_ files and group them by their number."""
    documents_by_number: Dict[str, Dict[str, Path]] = {}

    for file_path in Path(input_dir).glob("*.md"):
        match = BRD_TRD_PATTERN.match(file_path.name)
        if not match:
            continue

        doc_type, number = match.group(1).upper(), match.group(2)
        documents_by_number.setdefault(number, {})[doc_type] = file_path

    return documents_by_number


def pair_brd_trd_documents(input_dir: str) -> List[DocumentPair]:
    """Pair BRD and TRD documents that share the same number, logging each completed pairing."""
    documents_by_number = find_documents(input_dir)
    pairs: List[DocumentPair] = []

    for number in sorted(documents_by_number):
        docs = documents_by_number[number]
        brd_path = docs.get("BRD")
        trd_path = docs.get("TRD")

        if brd_path and trd_path:
            pairs.append(DocumentPair(number, brd_path, trd_path))
            logger.info(
                "Pairing completed for %s: BRD='%s' <-> TRD='%s'",
                number, brd_path.name, trd_path.name,
            )
        elif brd_path:
            logger.warning("No matching TRD found for BRD '%s' (number %s)", brd_path.name, number)
        elif trd_path:
            logger.warning("No matching BRD found for TRD '%s' (number %s)", trd_path.name, number)

    return pairs


if __name__ == "__main__":
    input_dir = Path(__file__).parent / "RAG_Input"
    paired = pair_brd_trd_documents(str(input_dir))
    logger.info("Total pairs completed: %d", len(paired))
