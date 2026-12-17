import os
import psycopg
from pgvector.psycopg import register_vector
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:password@localhost:5432/ragdb")

def get_connection():
    conn = psycopg.connect(DATABASE_URL, autocommit=True)
    register_vector(conn)
    return conn

def init_db():
    with psycopg.connect(DATABASE_URL, autocommit=True) as conn:
        # 1. Enable pgvector extension
        conn.execute("CREATE EXTENSION IF NOT EXISTS vector;")
        register_vector(conn)

        # 2. Create chunks table with vector(1536) for OpenAI text-embedding-3-small
        conn.execute("""
            CREATE TABLE IF NOT EXISTS document_chunks (
                id SERIAL PRIMARY KEY,
                doc_name TEXT NOT NULL,
                page_number INTEGER NOT NULL,
                content TEXT NOT NULL,
                embedding vector(384),
                tsv tsvector GENERATED ALWAYS AS (to_tsvector('english', content)) STORED
            );
        """)

        # 3. Create indexes for fast vector and keyword lookup
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_chunks_embedding 
            ON document_chunks USING hnsw (embedding vector_cosine_ops);
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_chunks_tsv 
            ON document_chunks USING gin (tsv);
        """)

if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")
