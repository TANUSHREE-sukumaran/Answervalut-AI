
import chromadb

CHROMA_DB_PATH = "vectorstore/chroma_db"
COLLECTION_NAME = "rag_documents"


def get_vector_collection():
    """Create or connect to the ChromaDB collection."""

    client = chromadb.PersistentClient(path=CHROMA_DB_PATH)

    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"}
    )

    return collection


def store_embeddings(
    embedded_chunks: list[dict],
    document_id: str
):
    """Store chunk text, embeddings, and metadata in ChromaDB."""

    collection = get_vector_collection()

    collection.upsert(
        ids=[
            f"{document_id}_{chunk['chunk_id']}"
            for chunk in embedded_chunks
        ],
        embeddings=[
            chunk["embedding"]
            for chunk in embedded_chunks
        ],
        documents=[
            chunk["text"]
            for chunk in embedded_chunks
        ],
        metadatas=[
            {
                "page_number": chunk["page_number"],
                "source": chunk["source"],
                "document_id": document_id
            }
            for chunk in embedded_chunks
        ]
    )

    return collection


def search_similar_chunks(
    query_embedding: list[float],
    document_id: str,
    top_k: int = 5
):
    """Retrieve the most similar chunks from a specific document."""

    collection = get_vector_collection()

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where={"document_id": document_id}
    )

    return results


def get_document_chunks(document_id: str) -> list[dict]:
    """Get all chunks belonging to a specific document."""

    collection = get_vector_collection()

    results = collection.get(
        where={"document_id": document_id},
        include=["documents", "metadatas"]
    )

    chunks = []

    for chunk_id, text, metadata in zip(
        results["ids"],
        results["documents"],
        results["metadatas"]
    ):
        chunks.append({
            "chunk_id": chunk_id,
            "text": text,
            "page_number": metadata["page_number"],
            "source": metadata["source"],
            "document_id": metadata["document_id"]
        })

    return chunks
