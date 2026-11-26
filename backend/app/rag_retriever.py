
from pathlib import Path
import json
import faiss

from sentence_transformers import SentenceTransformer

# --------------------------------------------------
# PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

INDEX_FILE = (
    PROJECT_ROOT / "data" / "processed"
    / "regulatory_index" / "regulatory_faiss.index"
)

METADATA_FILE = (
    PROJECT_ROOT / "data" / "processed"
    / "regulatory_index" / "regulatory_metadata.json"
)

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
TOP_K = 5


class RegulatoryRetriever:

    def __init__(self):
        print("Loading regulatory search engine...")

        if not INDEX_FILE.exists():
            raise FileNotFoundError(f"Index not found: {INDEX_FILE}")

        if not METADATA_FILE.exists():
            raise FileNotFoundError(f"Metadata not found: {METADATA_FILE}")

        self.index = faiss.read_index(str(INDEX_FILE))

        with METADATA_FILE.open("r", encoding="utf-8") as file:
            self.metadata = json.load(file)

        self.model = SentenceTransformer(
            MODEL_NAME,
            device="cpu"
        )

        if self.index.ntotal != len(self.metadata):
            raise ValueError(
                "Index and metadata counts do not match."
            )

        print("Regulatory search engine ready!")
        print("Indexed chunks:", self.index.ntotal)

    # --------------------------------------------------
    # JURISDICTION FILTER
    # --------------------------------------------------

    @staticmethod
    def _get_jurisdiction_value(jurisdiction, field):

        if jurisdiction is None:
            return None

        if isinstance(jurisdiction, dict):
            value = jurisdiction.get(field)
        else:
            value = getattr(jurisdiction, field, None)

        if value is None:
            return None

        return str(value).strip().lower()

    def _is_applicable(self, record, jurisdiction):

        if jurisdiction is None:
            return True

        requested_country = (
            self._get_jurisdiction_value(jurisdiction, "country")
        )

        requested_state = (
            self._get_jurisdiction_value(jurisdiction, "state")
        )

        source_country = str(
            record.get("country") or ""
        ).strip().lower()

        source_state = str(
            record.get("state") or ""
        ).strip().lower()

        scope = record.get("jurisdiction_scope", "unknown")

        # Country must match when source country is specified.
        if (
            requested_country
            and source_country
            and requested_country != source_country
        ):
            return False

        # National sources can be considered across states
        # within their country, subject to local adoption.
        if scope == "national":
            return True

        # State-specific sources require an exact state match.
        if scope == "state":
            return bool(
                requested_state
                and source_state
                and requested_state == source_state
            )

        # Unknown applicability must not be assumed.
        return False

    # --------------------------------------------------
    # SEMANTIC SEARCH
    # --------------------------------------------------

    def search(
        self,
        query,
        top_k=TOP_K,
        category=None,
        jurisdiction=None,
        source_type=None
    ):

        if not query or not query.strip():
            return []

        query_vector = self.model.encode(
            [query],
            convert_to_numpy=True,
            normalize_embeddings=True
        ).astype("float32")

        scores, indices = self.index.search(
            query_vector,
            self.index.ntotal
        )

        results = []

        for score, idx in zip(scores[0], indices[0]):

            if idx < 0:
                continue

            record = self.metadata[idx]

            # Existing category filter.
            if (
                category
                and record.get("category") != category
            ):
                continue

            # Source-type filter.
            if (
                source_type
                and record.get("source_type") != source_type
            ):
                continue

            # Jurisdiction filter.
            if not self._is_applicable(record, jurisdiction):
                continue

            results.append({
                "score": float(score),
                "document_name": record.get("document_name"),
                "category": record.get("category"),
                "source_type": record.get("source_type"),
                "jurisdiction_scope": record.get(
                    "jurisdiction_scope"
                ),
                "country": record.get("country"),
                "state": record.get("state"),
                "issuing_authority": record.get(
                    "issuing_authority"
                ),
                "legal_status": record.get("legal_status"),
                "applicability_note": record.get(
                    "applicability_note"
                ),
                "page_number": record.get("page_number"),
                "chunk_id": record.get("chunk_id"),
                "text": record.get("text"),
                "source_path": record.get("source_path")
            })

            if len(results) >= top_k:
                break

        return results


# --------------------------------------------------
# COMMAND-LINE TEST
# --------------------------------------------------

def main():

    retriever = RegulatoryRetriever()

    print("\nFORM/SPACE - REGULATORY SEARCH")
    print("Type 'exit' to stop.\n")

    while True:

        query = input("Enter your query: ").strip()

        if query.lower() == "exit":
            break

        state = input(
            "Enter state (e.g. Karnataka, Maharashtra): "
        ).strip()

        results = retriever.search(
            query=query,
            top_k=5,
            jurisdiction={
                "country": "India",
                "state": state
            },
            source_type="building_code"
        )

        if not results:
            print("\nNO APPLICABLE SOURCES FOUND.\n")
            continue

        for result in results:

            print("\nDocument:", result["document_name"])
            print("State:", result["state"] or "National")
            print("Scope:", result["jurisdiction_scope"])
            print("Page:", result["page_number"])
            print("Applicability:", result["applicability_note"])
            print("Text:", result["text"][:500])
            print("-" * 60)


if __name__ == "__main__":
    main()
