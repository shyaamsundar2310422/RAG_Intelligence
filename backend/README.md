# RAG Intelligence API

## Local setup

1. Create and activate a Python virtual environment.
2. Install dependencies: `pip install -r requirements.txt`.
3. Copy `.env.example` to `.env` and set a strong `APP_SECRET_KEY`.
4. Start Ollama and pull the model: `ollama pull gemma3:4b`.
5. Run `uvicorn app.main:app --reload --host 0.0.0.0 --port 8000` from this folder.

API docs: `http://localhost:8000/docs`.

## MVP security note

This scaffold uses signed, anonymous workspace tokens with a 30-day lifetime. It isolates documents between workspaces, but it is not account authentication or a substitute for production abuse controls. Before opening to unrestricted public traffic, add persistent rate limiting, bot protection, monitoring, backups, and preferably managed user authentication. Configure CORS to the exact deployed frontend origin. Never expose the Ollama port publicly.

## Deployment

The API and Ollama must run on persistent backend infrastructure. ChromaDB and the SQLite metadata database need persistent disk storage. Vercel is intended for the frontend only. Do not deploy this API on ephemeral storage without replacing local persistence.
