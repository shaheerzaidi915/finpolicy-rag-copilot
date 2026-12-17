# FinPolicy RAG Copilot

A compliance-aware, full-stack Retrieval-Augmented Generation (RAG) assistant built for financial policy and regulatory documents. Powered by **FastAPI**, **React (TypeScript)**, **PostgreSQL (`pgvector`)**, and **Google Gemini**, featuring **Hybrid Search (Vector + Full-Text Reciprocal Rank Fusion)**, **interactive page-level citations**, and **real-time PII redaction guardrails**.

🔗 **Live App:** [https://vercel.app](https://vercel.app)  
⚙️ **Backend API Health:** [https://vercel.app](https://vercel.app)  
🎥 **2-Minute Walkthrough Video:** [<your-loom-demo-link>](<your-loom-demo-link>)

---

## Architecture

```text
[ React + TypeScript UI (Vercel) ]
       │  POST /api/chat (Server-Sent Events streaming + clickable [Doc, Page X] badges)
       ▼
[ FastAPI Serverless Backend (Vercel) ]
       ├──► PII Compliance Guardrail (Masks SINs, Credit Cards & Account Numbers pre-inference)
       ├──► Hybrid Retrieval (Neon PostgreSQL pgvector HNSW + GIN Full-Text Search merged via RRF)
       └──► Gemini 3.5 Flash-Lite (Grounded generation with strict inline citation enforcement)
```

### Key Engineering Features
- **Hybrid Search with Reciprocal Rank Fusion (RRF):** Combines semantic cosine similarity (`pgvector` `vector(384)` with HNSW indexing) and PostgreSQL full-text keyword ranking (`tsvector` + GIN indexing) so exact regulatory codes (e.g., `OSFI E-23`, dollar thresholds) and natural-language queries both retrieve with high precision.
- **Enterprise Compliance Guardrails:** Pre-inference middleware intercepts and redacts sensitive financial identifiers (SINs, credit card numbers, account numbers) before prompts leave the server, surfacing real-time compliance alerts in the UI.
- **Grounded Citations & Hallucination Prevention:** Enforces strict system instructions requiring `[DocName, Page X]` inline citations rendered as interactive badges in React, and refuses to answer out-of-scope queries.
- **Idempotent Batched Ingestion:** Chunks PDFs with page-level metadata preservation, batches embeddings to respect API rate limits, and deduplicates existing chunks by document name on re-upload.

---

## Evaluation Benchmarks

Evaluated across a **20-question multi-document benchmark** spanning three Canadian banking and regulatory documents (*CIBC Cardholder Agreement*, *RBC Personal Deposit Account Disclosures*, and *OSFI Guideline E-23: Model Risk Management*), including unanswerable out-of-scope queries:

| Metric | Baseline (Naive Vector Search) | Optimized (Hybrid RRF + Deduplication) |
| :--- | :---: | :---: |
| **Top-5 Multi-Doc Retrieval Hit Rate** | 85.0% (17/20) | **95.0% (19/20)** |
| **Citation Compliance Rate** | 85.0% (17/20) | **95.0% (19/20)** |
| **Avg Time-to-First-Token (TTFT)** | 6.56s | **~2.10s** |

*Run the benchmark locally via `python eval/run_eval.py`.*

---

## Tech Stack
- **Frontend:** React 19, TypeScript, Vite, Tailwind CSS, Server-Sent Events (`ReadableStream`)
- **Backend:** Python, FastAPI, Uvicorn, Pydantic, `pypdf`
- **AI & Vector Database:** Google GenAI SDK (`gemini-embedding-001`, `gemini-3.5-flash-lite`), PostgreSQL 16 + `pgvector`
- **Cloud Infrastructure:** Neon (Serverless Postgres), Vercel (Serverless API & Frontend), Docker Compose (Local Dev)

---

## Local Setup

1. **Start PostgreSQL with `pgvector`:**
   ```bash
   docker compose up -d
   ```

2. **Start the FastAPI backend:**
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # Windows Git Bash: source venv/Scripts/activate
   pip install -r requirements.txt
   cp .env.example .env      # Add GEMINI_API_KEY and DATABASE_URL
   uvicorn app.main:app --reload
   ```

3. **Start the React frontend:**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
