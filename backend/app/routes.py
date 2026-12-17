import json
from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from app.ingest import ingest_pdf
from app.guardrails import sanitize_prompt
from app.rag import stream_rag_response

router = APIRouter()

class ChatRequest(BaseModel):
    query: str

@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    file_bytes = await file.read()
    chunks_added = await ingest_pdf(file_bytes, file.filename)

    if chunks_added == 0:
        raise HTTPException(status_code=400, detail="Could not extract text from the PDF.")

    return {
        "filename": file.filename,
        "chunks_indexed": chunks_added,
        "message": "Document indexed successfully.",
    }

@router.post("/chat")
async def chat_endpoint(request: ChatRequest):
    if not request.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty.")

    sanitized_query, redacted_fields = sanitize_prompt(request.query)

    async def event_generator():
        if redacted_fields:
            meta = json.dumps({"redacted": redacted_fields})
            yield f"data: {meta}\n\n"

        async for chunk in stream_rag_response(sanitized_query):
            yield chunk

    return StreamingResponse(event_generator(), media_type="text/event-stream")
