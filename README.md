# RAG Intelligence

A public-facing document Q&A application built around the original RAG prototype.

## Repository layout
- `backend/` — FastAPI API, PDF ingestion, MiniLM embeddings, ChromaDB retrieval, Gemma 3 via Ollama.
- `frontend/` — React + Vite + TypeScript + Tailwind-based dark SaaS interface, deployable to Vercel.
- `app.py`, `ingest.py`, `retrieve.py`, `test_llm.py` — original prototype files retained for reference during migration.

## Local development
See `backend/README.md` for API setup. For the frontend:

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Set `VITE_API_BASE_URL` to the FastAPI server URL. The API's `CORS_ORIGINS` must include the frontend origin.

## Important deployment note
Vercel hosts the frontend. FastAPI, Ollama, ChromaDB, and persistent metadata storage must run on persistent backend infrastructure. The backend must not use ephemeral disk for ChromaDB. Keep Ollama bound to localhost/private networking and expose only the FastAPI HTTPS endpoint.

## Current MVP limitations
- Anonymous signed browser workspaces; not full user accounts.
- PDF text extraction only; scanned PDFs need OCR.
- No streaming responses or persistent chat history yet.
- Add production rate limiting, bot protection, monitoring, backup/restore, and operational controls before broad public launch.
