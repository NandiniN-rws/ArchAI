
from pathlib import Path
from pypdf import PdfReader
import json
import re

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REGULATIONS_DIR = PROJECT_ROOT / "docs" / "regulations"
OUTPUT_DIR = PROJECT_ROOT / "data" / "processed"

OUTPUT_FILE = OUTPUT_DIR / "regulatory_pages.jsonl"

def clean_text(text):
    if not text:
        return ""

    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()

def identify_category(pdf_path):
    folder = pdf_path.parent.name.lower()

    categories = {
        "nbc": "building_code",
        "karnataka": "karnataka_regulation",
        "griha": "sustainability_rating",
        "svagriha": "sustainability_rating"
    }

    return categories.get(folder, "other")

def extract_documents():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    pdf_files = sorted(REGULATIONS_DIR.rglob("*.pdf"))

    if not pdf_files:
        print("No PDF documents found.")
        return

    total_pages = 0
    empty_pages = 0
    document_count = 0

    with OUTPUT_FILE.open("w", encoding="utf-8") as output:

        for pdf_path in pdf_files:
            print(f"\nProcessing: {pdf_path.name}")

            try:
                reader = PdfReader(str(pdf_path))
                document_count += 1

                for page_number, page in enumerate(reader.pages, start=1):
                    raw_text = page.extract_text() or ""
                    page_text = clean_text(raw_text)

                    record = {
                        "document_id": pdf_path.stem,
                        "document_name": pdf_path.name,
                        "category": identify_category(pdf_path),
                        "source_path": str(
                            pdf_path.relative_to(PROJECT_ROOT)
                        ),
                        "page_number": page_number,
                        "text": page_text,
                        "character_count": len(page_text),
                        "extraction_status": (
                            "success" if page_text else "empty"
                        )
                    }

                    output.write(
                        json.dumps(record, ensure_ascii=False) + "\n"
                    )

                    total_pages += 1

                    if not page_text:
                        empty_pages += 1

                print(f"Pages extracted: {len(reader.pages)}")

            except Exception as error:
                print(f"ERROR processing {pdf_path.name}: {error}")

    print("\n" + "=" * 55)
    print("REGULATORY EXTRACTION COMPLETED")
    print("=" * 55)
    print(f"Documents: {document_count}")
    print(f"Total pages: {total_pages}")
    print(f"Empty pages: {empty_pages}")
    print(f"Pages with text: {total_pages - empty_pages}")
    print(f"Output: {OUTPUT_FILE}")

if __name__ == "__main__":
    extract_documents()
