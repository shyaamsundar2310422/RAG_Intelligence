from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4
import logging
from fastapi import FastAPI, Depends, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from .config import settings
from .database import init_db, add_document, list_documents, delete_document
from .security import create_workspace_token, get_workspace_id
from .rag import index_pdf, remove_document, answer_question

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("rag-intelligence")

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(title="RAG Intelligence API", version="0.1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=list(settings.cors_origins),
                   allow_credentials=False, allow_methods=["GET", "POST", "DELETE"],
                   allow_headers=["Authorization", "Content-Type"])

class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)

@app.get("/api/health")
def health():
    return {"status": "ok", "service": "rag-intelligence-api"}

@app.post("/api/session")
def create_session():
    workspace_id, token = create_workspace_token()
    return {"workspace_id": workspace_id, "access_token": token, "token_type": "bearer"}

@app.get("/api/documents")
def documents(workspace_id: str = Depends(get_workspace_id)):
    return {"documents": list_documents(workspace_id)}

@app.post("/api/documents", status_code=201)
async def upload_document(file: UploadFile = File(...), workspace_id: str = Depends(get_workspace_id)):
    filename = Path(file.filename or "document.pdf").name
    if Path(filename).suffix.lower() != ".pdf":
        raise HTTPException(status_code=415, detail="Only PDF files are supported in this version.")
    raw = await file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    if len(raw) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"File exceeds the {settings.max_upload_mb} MB limit.")
    if not raw:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")
    try:
        doc_id, chunks = index_pdf(raw, filename, workspace_id)
        add_document(doc_id, workspace_id, filename, chunks)
        return {"id": doc_id, "filename": filename, "chunks": chunks, "status": "indexed"}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        logger.exception("Document indexing failed")
        raise HTTPException(status_code=503, detail="Document indexing failed. Check the backend model services.") from exc

@app.delete("/api/documents/{document_id}")
def delete_one(document_id: str, workspace_id: str = Depends(get_workspace_id)):
    if not delete_document(document_id, workspace_id):
        raise HTTPException(status_code=404, detail="Document not found.")
    remove_document(document_id, workspace_id)
    return {"status": "deleted"}

@app.post("/api/chat")
def chat(payload: ChatRequest, workspace_id: str = Depends(get_workspace_id)):
    try:
        return answer_question(payload.question, workspace_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        logger.exception("Chat request failed")
        raise HTTPException(status_code=503, detail="The AI service is temporarily unavailable. Check Ollama and try again.") from exc
