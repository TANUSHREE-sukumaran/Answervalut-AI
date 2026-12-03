
import re
from rank_bm25 import BM25Okapi

from backend.app.retrieval.vector_store import get_document_chunks


def tokenize_text(text: str) -> list[str]:
    """Convert text into lowercase words and remove punctuation."""

    return re.findall(r"\b\w+\b", text.lower())


class BM25Retriever:

    def __init__(self, chunks: list[dict], document_id: str):
        # Keep only chunks belonging to the requested document.
        self.chunks = [
            chunk for chunk in chunks
            if chunk.get("document_id") == document_id
        ]

        if not self.chunks:
            raise ValueError(
                f"No chunks found for document: {document_id}"
            )

        # Tokenize every chunk.
        tokenized_chunks = [
            tokenize_text(chunk["text"])
            for chunk in self.chunks
        ]

        # Build the BM25 index.
        self.bm25 = BM25Okapi(tokenized_chunks)

    def retrieve(
        self,
        query: str,
        top_k: int = 5
    ) -> list[dict]:
        """Retrieve relevant chunks using keyword matching."""

        tokenized_query = tokenize_text(query)

        scores = self.bm25.get_scores(tokenized_query)

        ranked_indices = sorted(
            range(len(scores)),
            key=lambda i: scores[i],
            reverse=True
        )

        results = []

        for i in ranked_indices[:top_k]:
            chunk = self.chunks[i].copy()
            chunk["bm25_score"] = float(scores[i])
            results.append(chunk)

        return results


def build_bm25_retriever(document_id: str):
    """Build a BM25 retriever for a specific document."""

    chunks = get_document_chunks(document_id)

    retriever = BM25Retriever(
        chunks=chunks,
        document_id=document_id
    )

    return retriever
