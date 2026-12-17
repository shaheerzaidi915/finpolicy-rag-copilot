import asyncio
import io
from pypdf import PdfReader
from app.db import get_connection
from app.rag import get_embeddings_batch

def chunk_text(text: str, chunk_size: int = 800, overlap: int = 150) -> list[str]:
    chunks = []
    start = 0
    text_len = len(text)
    while start < text_len:
        end = start + chunk_size
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        start += chunk_size - overlap
    return chunks

async def ingest_pdf(file_bytes: bytes, doc_name: str) -> int:
    reader = PdfReader(io.BytesIO(file_bytes))
    raw_items = []

    for page_idx, page in enumerate(reader.pages):
        page_number = page_idx + 1
        raw_text = page.extract_text() or ""
        if not raw_text.strip():
            continue

        for chunk in chunk_text(raw_text):
            raw_items.append((doc_name, page_number, chunk))

    if not raw_items:
        return 0

    records = []
    batch_size = 80
    for i in range(0, len(raw_items), batch_size):  
        if i > 0:
            await asyncio.sleep(62)
        batch = raw_items[i : i + batch_size]
        embeddings = await get_embeddings_batch([item[2] for item in batch])
        for (d_name, p_num, chunk_txt), emb in zip(batch, embeddings):
            records.append((d_name, p_num, chunk_txt, emb))

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM document_chunks WHERE doc_name = %s", (doc_name,))
            cur.executemany(
                """
                INSERT INTO document_chunks (doc_name, page_number, content, embedding)
                VALUES (%s, %s, %s, %s)
                """,
                records,
            )

    return len(records)
