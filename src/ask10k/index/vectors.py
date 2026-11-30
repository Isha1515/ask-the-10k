"""Embed every chunk with bge-small and store the vectors in pgvector."""

from sentence_transformers import SentenceTransformer

from ask10k.db import connect

MODEL_NAME = "BAAI/bge-small-en-v1.5"
DIM = 384  # bge-small produces 384 numbers per text
BATCH_SIZE = 32

ADD_EMBEDDING = f"""
ALTER TABLE chunks ADD COLUMN IF NOT EXISTS embedding vector({DIM});
CREATE INDEX IF NOT EXISTS chunks_embedding_idx ON chunks USING hnsw (embedding vector_cosine_ops);
"""


def load_model() -> SentenceTransformer:
    return SentenceTransformer(MODEL_NAME)


def embed_missing_chunks() -> int:
    """Embed every chunk that has no vector yet. Returns how many were embedded."""
    model = load_model()
    with connect() as conn:
        conn.execute(ADD_EMBEDDING)
        rows = conn.execute(
            "SELECT id, text FROM chunks WHERE embedding IS NULL ORDER BY id"
        ).fetchall()
        for start in range(0, len(rows), BATCH_SIZE):
            batch = rows[start : start + BATCH_SIZE]
            # normalize=True makes cosine similarity equal to a dot product.
            vectors = model.encode([text for _, text in batch], normalize_embeddings=True)
            params = [
                ("[" + ",".join(f"{x:.6f}" for x in vec) + "]", chunk_id)
                for (chunk_id, _), vec in zip(batch, vectors, strict=True)
            ]
            with conn.cursor() as cur:
                cur.executemany("UPDATE chunks SET embedding = %s::vector WHERE id = %s", params)
    return len(rows)


if __name__ == "__main__":
    print(f"embedded {embed_missing_chunks()} chunks")
