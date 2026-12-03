
from sentence_transformers import CrossEncoder

RERANKER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"


def load_reranker():
    """Load the CrossEncoder reranking model."""

    model = CrossEncoder(RERANKER_MODEL)
    return model


def rerank_chunks(
    query: str,
    chunks: list[dict],
    model: CrossEncoder,
    top_k: int = 5
) -> list[dict]:
    """Rerank retrieved chunks based on query relevance."""

    pairs = [
        (query, chunk["text"])
        for chunk in chunks
    ]

    scores = model.predict(pairs)

    reranked_results = []

    for chunk, score in zip(chunks, scores):
        result = chunk.copy()
        result["rerank_score"] = float(score)
        reranked_results.append(result)

    reranked_results.sort(
        key=lambda item: item["rerank_score"],
        reverse=True
    )

    return reranked_results[:top_k]
