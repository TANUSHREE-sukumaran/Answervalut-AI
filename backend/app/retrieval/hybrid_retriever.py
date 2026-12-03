
from backend.app.retrieval.bm25_retriever import build_bm25_retriever
from backend.app.retrieval.vector_store import search_similar_chunks
from backend.app.ingestion.embedding import load_embedding_model
from backend.app.retrieval.reranker import rerank_chunks


def reciprocal_rank_fusion(
    bm25_results: list[dict],
    vector_results: list[dict],
    k: int = 60,
    top_k: int = 10
) -> list[dict]:
    """Combine BM25 and vector rankings using RRF."""

    fused_scores = {}
    chunk_lookup = {}

    for results in [bm25_results, vector_results]:
        for rank, chunk in enumerate(results, start=1):
            chunk_id = chunk["chunk_id"]

            if chunk_id not in fused_scores:
                fused_scores[chunk_id] = 0.0
                chunk_lookup[chunk_id] = chunk

            fused_scores[chunk_id] += 1 / (k + rank)

    ranked_chunks = sorted(
        fused_scores.items(),
        key=lambda item: item[1],
        reverse=True
    )

    final_results = []

    for chunk_id, score in ranked_chunks[:top_k]:
        chunk = chunk_lookup[chunk_id].copy()
        chunk["rrf_score"] = score
        final_results.append(chunk)

    return final_results


def hybrid_search(
    query: str,
    document_id: str,
    top_k: int = 10
) -> list[dict]:
    """Retrieve document-specific chunks using BM25 and vector search."""

    bm25_retriever = build_bm25_retriever(document_id)

    bm25_results = bm25_retriever.retrieve(
        query,
        top_k=top_k
    )

    embedding_model = load_embedding_model()
    query_embedding = embedding_model.encode(query).tolist()

    vector_data = search_similar_chunks(
        query_embedding=query_embedding,
        document_id=document_id,
        top_k=top_k
    )

    vector_results = []

    for chunk_id, text, metadata in zip(
        vector_data["ids"][0],
        vector_data["documents"][0],
        vector_data["metadatas"][0]
    ):
        vector_results.append({
            "chunk_id": chunk_id,
            "text": text,
            "page_number": metadata["page_number"],
            "source": metadata["source"],
            "document_id": metadata["document_id"]
        })

    return reciprocal_rank_fusion(
        bm25_results=bm25_results,
        vector_results=vector_results,
        top_k=top_k
    )


def hybrid_search_and_rerank(
    query: str,
    document_id: str,
    reranker_model,
    top_k: int = 5
) -> list[dict]:
    """Perform hybrid retrieval followed by CrossEncoder reranking."""

    hybrid_results = hybrid_search(
        query=query,
        document_id=document_id,
        top_k=10
    )

    final_results = rerank_chunks(
        query=query,
        chunks=hybrid_results,
        model=reranker_model,
        top_k=top_k
    )

    return final_results
