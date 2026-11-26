
from pathlib import Path
from pypdf import PdfReader

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REGULATIONS_DIR = PROJECT_ROOT / "docs" / "regulations"

def inspect_pdf(pdf_path):
    print("\n" + "=" * 65)
    print(f"FILE: {pdf_path.name}")
    print("=" * 65)

    try:
        reader = PdfReader(str(pdf_path))
        page_count = len(reader.pages)

        print(f"Pages: {page_count}")

        total_chars = 0

        for page_number, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            total_chars += len(text)

            if page_number <= 2:
                print(f"\n--- PAGE {page_number} ---")
                print(text[:700] if text.strip() else "[No extractable text]")

        print(f"\nTotal extracted characters: {total_chars}")

        if total_chars == 0:
            print("STATUS: Likely scanned PDF. OCR may be needed.")
        else:
            print("STATUS: Text extraction successful.")

    except Exception as error:
        print(f"ERROR: {error}")

def main():
    pdf_files = list(REGULATIONS_DIR.rglob("*.pdf"))

    print(f"Regulations folder: {REGULATIONS_DIR}")
    print(f"PDF files found: {len(pdf_files)}")

    if not pdf_files:
        print("No PDFs found. Check the folder structure.")
        return

    for pdf_path in pdf_files:
        inspect_pdf(pdf_path)

if __name__ == "__main__":
    main()
