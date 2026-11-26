
from pathlib import Path
import json
import numpy as np
import faiss

from sentence_transformers import SentenceTransformer

# --------------------------------------------------
# PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = PROJECT_ROOT / "data" / "processed" / "regulatory_chunks.jsonl"
OUTPUT_DIR = PROJECT_ROOT / "data" / "processed" / "regulatory_index"

INDEX_FILE = OUTPUT_DIR / "regulatory_faiss.index"
METADATA_FILE = OUTPUT_DIR / "regulatory_metadata.json"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
BATCH_SIZE = 32


# --------------------------------------------------
# DOCUMENT APPLICABILITY REGISTRY
# --------------------------------------------------

DOCUMENT_REGISTRY = {
    "Booklet-Guide-for-Using-NBC-2016.pdf": {
        "source_type": "building_code",
        "jurisdiction_scope": "national",
        "country": "India",
        "state": None,
        "issuing_authority": "Bureau of Indian Standards",
        "legal_status": "reference_code",
        "applicability_note": (
            "National building code reference. Verify adoption and "
            "applicability by the relevant local authority."
        )
    },

    "Karnataka-Model-Building-Byelaws--2017-Finalpdf2.pdf": {
        "source_type": "building_code",
        "jurisdiction_scope": "state",
        "country": "India",
        "state": "Karnataka",
        "issuing_authority": "Government of Karnataka",
        "legal_status": "state_model_bye_law",
        "applicability_note": (
            "Karnataka-specific model building bye-laws. Verify local "
            "adoption, amendments and authority applicability."
        )
    },

    "GRIHA-Version-6-V1_1.pdf": {
        "source_type": "sustainability_rating",
        "jurisdiction_scope": "national",
        "country": "India",
        "state": None,
        "issuing_authority": "GRIHA Council",
        "legal_status": "voluntary_rating_system",
        "applicability_note": (
            "GRIHA V6 sustainability rating framework. Not a statutory "
            "building permission or mandatory building code."
        )
    },

    "SVAGRIHA_V.3_Abridged_Manual_V1.pdf": {
        "source_type": "sustainability_rating",
        "jurisdiction_scope": "national",
        "country": "India",
        "state": None,
        "issuing_authority": "GRIHA Council",
        "legal_status": "voluntary_rating_system",
        "applicability_note": (
            "SVAGRIHA V3 sustainability rating framework. Not a statutory "
            "building permission or mandatory building code."
        )
    }
}


def load_chunks():
    """Load regulatory chunks and attach source applicability metadata."""

    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Chunk file not found: {INPUT_FILE}")

    chunks = []

    with INPUT_FILE.open("r", encoding="utf-8") as file:
        for line in file:
            if not line.strip():
                continue

            record = json.loads(line)

            if not record.get("text", "").strip():
                continue

            document_name = record.get("document_name", "")
            source_info = DOCUMENT_REGISTRY.get(document_name)

            if source_info is None:
                print(
                    f"WARNING: No document registry entry for: "
                    f"{document_name}"
                )
                source_info = {
                    "source_type": record.get("category", "unknown"),
                    "jurisdiction_scope": "unknown",
                    "country": None,
                    "state": None,
                    "issuing_authority": None,
                    "legal_status": "unverified",
                    "applicability_note": (
                        "Source applicability has not been verified."
                    )
                }

            record.update(source_info)
            chunks.append(record)

    return chunks


def generate_embeddings(chunks, model):
    """Convert chunk text into normalized semantic vectors."""

    texts = [chunk["text"] for chunk in chunks]

    embeddings = model.encode(
        texts,
        batch_size=BATCH_SIZE,
        show_progress_bar=True,
        convert_to_numpy=True,
        normalize_embeddings=True
    )

    return np.asarray(embeddings, dtype="float32")


def build_faiss_index(embeddings):
    """Create cosine-similarity FAISS index."""

    dimension = embeddings.shape[1]

    index = faiss.IndexFlatIP(dimension)
    index.add(embeddings)

    return index


def save_outputs(index, chunks):
    """Save index and enriched metadata together."""

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if index.ntotal != len(chunks):
        raise ValueError(
            "Index and metadata count mismatch. "
            "Refusing to save inconsistent files."
        )

    faiss.write_index(index, str(INDEX_FILE))

    with METADATA_FILE.open("w", encoding="utf-8") as file:
        json.dump(
            chunks,
            file,
            ensure_ascii=False,
            indent=2
        )

    print("\nSaved FAISS index:", INDEX_FILE)
    print("Saved metadata:", METADATA_FILE)


def main():

    print("=" * 60)
    print("FORM/SPACE - JURISDICTION-AWARE REGULATORY INDEX")
    print("=" * 60)

    print("\nLoading regulatory chunks...")
    chunks = load_chunks()

    print("Total chunks:", len(chunks))

    if not chunks:
        raise ValueError("No valid regulatory chunks found.")

    print("\nDocument applicability summary:")

    for document_name in sorted(
        set(chunk["document_name"] for chunk in chunks)
    ):
        matching = [
            chunk for chunk in chunks
            if chunk["document_name"] == document_name
        ]

        print(
            f"- {document_name}: {len(matching)} chunks | "
            f"{matching[0]['jurisdiction_scope']} | "
            f"{matching[0]['source_type']}"
        )

    print("\nLoading embedding model:", MODEL_NAME)

    model = SentenceTransformer(
        MODEL_NAME,
        device="cpu"
    )

    print("\nGenerating semantic embeddings...")
    embeddings = generate_embeddings(chunks, model)

    print("Embedding shape:", embeddings.shape)

    print("\nBuilding FAISS index...")
    index = build_faiss_index(embeddings)

    print("\nSaving index and metadata...")
    save_outputs(index, chunks)

    print("\n" + "=" * 60)
    print("INDEXING COMPLETED SUCCESSFULLY")
    print("=" * 60)

    print("Total vectors:", index.ntotal)
    print("Vector dimensions:", embeddings.shape[1])


if __name__ == "__main__":
    main()
