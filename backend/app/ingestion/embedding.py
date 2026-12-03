
from sentence_transformers import SentenceTransformer


MODEL_NAME = "all-MiniLM-L6-v2"


def load_embedding_model():
    """Load the Sentence Transformer embedding model."""
    model = SentenceTransformer(MODEL_NAME)
    return model


def generate_embeddings(
    chunks: list[dict],
    model: SentenceTransformer
) -> list[dict]:
    """Generate embeddings for all text chunks."""

    texts = [chunk["text"] for chunk in chunks]

    embeddings = model.encode(
        texts,
        show_progress_bar=True,
        convert_to_numpy=True
    )

    embedded_chunks = []

    for chunk, embedding in zip(chunks, embeddings):
        embedded_chunks.append({
            **chunk,
            "embedding": embedding.tolist()
        })

    return embedded_chunks
