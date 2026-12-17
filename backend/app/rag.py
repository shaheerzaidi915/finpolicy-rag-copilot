import os
import json
from typing import AsyncGenerator
from google import genai
from google.genai import types
from app.db import get_connection

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

EMBEDDING_MODEL = "gemini-embedding-001"
CHAT_MODEL = "gemini-3.5-flash-lite"

async def get_embedding(text: str) -> list[float]:
    response = await client.aio.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=text.replace("\n", " "),
        config=types.EmbedContentConfig(output_dimensionality=384),
    )
    return response.embeddings[0].values

async def get_embeddings_batch(texts: list[str]) -> list[list[float]]:
    cleaned = [t.replace("\n", " ") for t in texts]
    response = await client.aio.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=cleaned,
        config=types.EmbedContentConfig(output_dimensionality=384),
    )
    return [e.values for e in response.embeddings]


def retrieve_hybrid_chunks(query: str, query_embedding: list[float], top_k: int = 5) -> list[dict]:
    """
    Combines vector cosine similarity and PostgreSQL keyword ranking
    using Reciprocal Rank Fusion (RRF).
    """
    sql = """
    WITH vector_search AS (
        SELECT id, doc_name, page_number, content,
               ROW_NUMBER() OVER (ORDER BY embedding <=> %s::vector) AS rank
        FROM document_chunks
        LIMIT 20
    ),
    keyword_search AS (
        SELECT id, doc_name, page_number, content,
               ROW_NUMBER() OVER (ORDER BY ts_rank_cd(tsv, plainto_tsquery('english', %s)) DESC) AS rank
        FROM document_chunks
        WHERE tsv @@ plainto_tsquery('english', %s)
        LIMIT 20
    )
    SELECT
        COALESCE(v.doc_name, k.doc_name) AS doc_name,
        COALESCE(v.page_number, k.page_number) AS page_number,
        COALESCE(v.content, k.content) AS content,
        COALESCE(1.0 / (60 + v.rank), 0.0) + COALESCE(1.0 / (60 + k.rank), 0.0) AS rrf_score
    FROM vector_search v
    FULL OUTER JOIN keyword_search k ON v.id = k.id
    ORDER BY rrf_score DESC
    LIMIT %s;
    """
    with get_connection() as conn:
        rows = conn.execute(sql, (query_embedding, query, query, top_k)).fetchall()
        return [
            {"doc_name": r[0], "page_number": r[1], "content": r[2]}
            for r in rows
        ]

async def stream_rag_response(user_query: str) -> AsyncGenerator[str, None]:
    # 1. Embed the query and fetch top chunks
    query_embedding = await get_embedding(user_query)
    chunks = retrieve_hybrid_chunks(user_query, query_embedding, top_k=5)

    if not chunks:
        yield f"data: {json.dumps({'token': 'No relevant policy documents found. Please upload a PDF first.'})}\n\n"
        yield "data: [DONE]\n\n"
        return

    # 2. Format context with explicit source metadata
    context_blocks = [
        f"[{c['doc_name']}, Page {c['page_number']}]:\n{c['content']}"
        for c in chunks
    ]
    formatted_context = "\n\n---\n\n".join(context_blocks)

    system_prompt = (
        "You are a compliance-focused financial policy assistant. "
        "Answer the user's question STRICTLY using the provided context below. "
        "Every factual claim MUST include an inline citation formatted exactly as [DocName, Page X]. "
        "If the context does not contain enough information to answer, state that clearly and do not guess.\n\n"
        f"CONTEXT:\n{formatted_context}"
    )

    # 3. Stream completion tokens as Server-Sent Events (SSE)
    stream = await client.aio.models.generate_content_stream(
        model=CHAT_MODEL,
        contents=user_query,
        config=types.GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=0.1,
        ),
    )

    async for chunk in stream:
        if chunk.text:
            yield f"data: {json.dumps({'token': chunk.text})}\n\n"

    yield "data: [DONE]\n\n"
