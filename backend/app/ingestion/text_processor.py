
import re

from langchain_text_splitters import RecursiveCharacterTextSplitter


def clean_text(text: str) -> str:
    """Clean unnecessary whitespace while preserving paragraph structure."""

    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text)
    return text.strip()


def create_chunks(
    pages: list[dict],
    chunk_size: int = 500,
    chunk_overlap: int = 100
) -> list[dict]:
    """Split PDF page text into smaller chunks while preserving metadata."""

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""]
    )

    chunks = []

    for page in pages:
        cleaned_text = clean_text(page["text"])

        page_chunks = splitter.split_text(cleaned_text)

        for chunk_index, chunk_text in enumerate(page_chunks):
            chunks.append({
                "chunk_id": f"{page['source']}_page_{page['page_number']}_chunk_{chunk_index}",
                "text": chunk_text,
                "page_number": page["page_number"],
                "source": page["source"]
            })

    return chunks
