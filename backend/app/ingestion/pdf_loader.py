
from pathlib import Path
import pymupdf


def extract_text_from_pdf(pdf_path: str | Path) -> list[dict]:
    """
    Extract text from every page of a PDF.
    Returns page-wise text with source information.
    """

    pdf_path = Path(pdf_path)

    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    if pdf_path.suffix.lower() != ".pdf":
        raise ValueError("Only PDF files are supported.")

    pages = []

    with pymupdf.open(pdf_path) as document:
        for page_number, page in enumerate(document, start=1):
            text = page.get_text("text").strip()

            if text:
                pages.append({
                    "page_number": page_number,
                    "text": text,
                    "source": pdf_path.name
                })

    if not pages:
        raise ValueError(
            "No extractable text found in the PDF. "
            "The PDF may contain scanned images."
        )

    return pages
