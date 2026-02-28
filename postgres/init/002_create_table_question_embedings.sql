CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS question_embeddings (
    question_id text PRIMARY KEY,
    question text NOT NULL,
    embedding vector(768) NOT NULL
);

CREATE INDEX IF NOT EXISTS question_embeddings_embedding_hnsw_idx
ON question_embeddings
USING hnsw (embedding vector_cosine_ops);
