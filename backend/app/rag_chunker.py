
from pathlib import Path
import json
import re

# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = PROJECT_ROOT / "data" / "processed" / "regulatory_pages.jsonl"
OUTPUT_FILE = PROJECT_ROOT / "data" / "processed" / "regulatory_chunks.jsonl"

# Chunk configuration
CHUNK_SIZE = 1200
CHUNK_OVERLAP = 200


def clean_text(text):
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def split_into_chunks(text):
    """Split text into overlapping chunks without losing page context."""

    text = clean_text(text)

    if not text:
        return []

    chunks = []
    start = 0

    while start < len(text):
        end = min(start + CHUNK_SIZE, len(text))

        # Try to end at a word boundary
        if end < len(text):
            boundary = text.rfind(" ", start, end)
            if boundary > start:
                end = boundary

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        start = max(0, end - CHUNK_OVERLAP)

    return chunks


def process_regulations():

    if not INPUT_FILE.exists():
        print(f"ERROR: Input file not found: {INPUT_FILE}")
        return

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    total_pages = 0
    total_chunks = 0
    skipped_pages = 0

    with INPUT_FILE.open("r", encoding="utf-8") as source, \
         OUTPUT_FILE.open("w", encoding="utf-8") as output:

        for line in source:

            if not line.strip():
                continue

            page = json.loads(line)
            total_pages += 1

            page_text = page.get("text", "")

            if not page_text.strip():
                skipped_pages += 1
                continue

            chunks = split_into_chunks(page_text)

            for index, chunk_text in enumerate(chunks):

                record = {
                    "chunk_id": (
                        f"{page['document_id']}_"
                        f"page_{page['page_number']}_"
                        f"chunk_{index + 1}"
                    ),
                    "document_id": page["document_id"],
                    "document_name": page["document_name"],
                    "category": page["category"],
                    "source_path": page["source_path"],
                    "page_number": page["page_number"],
                    "chunk_number": index + 1,
                    "text": chunk_text,
                    "character_count": len(chunk_text)
                }

                output.write(
                    json.dumps(record, ensure_ascii=False) + "\n"
                )

                total_chunks += 1

    print("\n" + "=" * 55)
    print("REGULATORY CHUNKING COMPLETED")
    print("=" * 55)
    print(f"Pages processed: {total_pages}")
    print(f"Empty pages skipped: {skipped_pages}")
    print(f"Total chunks created: {total_chunks}")
    print(f"Chunk size: {CHUNK_SIZE}")
    print(f"Chunk overlap: {CHUNK_OVERLAP}")
    print(f"Output: {OUTPUT_FILE}")


if __name__ == "__main__":
    process_regulations()
