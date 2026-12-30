from pathlib import Path
from uuid import uuid4
import chromadb
import ollama
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer
from .config import settings

Path(settings.chroma_path).mkdir(parents=True, exist_ok=True)
_chroma = chromadb.PersistentClient(path=settings.chroma_path)
_collection = _chroma.get_or_create_collection(name="rag_chunks", metadata={"hnsw:space": "cosine"})
_embedder = None
_ollama = ollama.Client(host=settings.ollama_host)

def embedder():
    global _embedder
    if _embedder is None:
        _embedder = SentenceTransformer(settings.embedding_model)
    return _embedder

def extract_pdf_pages(raw: bytes) -> list[tuple[int, str]]:
    import io
    reader = PdfReader(io.BytesIO(raw))
    pages = []
    for page_number, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            pages.append((page_number, text))
    return pages

def split_text(text: str, chunk_size: int = 900, overlap: int = 140) -> list[str]:
    words = text.split()
    chunks, start = [], 0
    while start < len(words):
        end = min(start + chunk_size, len(words))
        chunks.append(" ".join(words[start:end]))
        if end == len(words):
            break
        start = max(end - overlap, start + 1)
    return chunks

def index_pdf(raw: bytes, filename: str, workspace_id: str) -> tuple[str, int]:
    pages = extract_pdf_pages(raw)
    if not pages:
        raise ValueError("No readable text was found in this PDF. Scanned PDFs need OCR support.")
    chunks, metadata = [], []
    doc_id = str(uuid4())
    for page_no, page_text in pages:
        for chunk_no, chunk in enumerate(split_text(page_text)):
            chunks.append(chunk)
            metadata.append({"workspace_id": workspace_id, "document_id": doc_id,
                             "filename": filename, "page": page_no, "chunk": chunk_no})
    if not chunks:
        raise ValueError("This PDF did not contain enough text to index.")
    vectors = embedder().encode(chunks, show_progress_bar=False).tolist()
    ids = [str(uuid4()) for _ in chunks]
    _collection.add(ids=ids, documents=chunks, embeddings=vectors, metadatas=metadata)
    return doc_id, len(chunks)

def remove_document(doc_id: str, workspace_id: str):
    _collection.delete(where={"$and": [{"workspace_id": workspace_id}, {"document_id": doc_id}]})

def answer_question(question: str, workspace_id: str) -> dict:
    question = question.strip()
    if not question:
        raise ValueError("Enter a question first.")
    count = _collection.count()
    if count == 0:
        raise ValueError("Upload a PDF before asking a question.")
    query_vector = embedder().encode(question).tolist()
    result = _collection.query(query_embeddings=[query_vector], n_results=min(4, count),
                               where={"workspace_id": workspace_id},
                               include=["documents", "metadatas", "distances"])
    docs = (result.get("documents") or [[]])[0]
    metas = (result.get("metadatas") or [[]])[0]
    distances = (result.get("distances") or [[]])[0]
    if not docs:
        raise ValueError("No documents are available in this workspace. Upload a PDF first.")
    context = "\n\n".join(f"[Source: {m['filename']}, page {m['page']}]\n{d}" for d, m in zip(docs, metas))
    prompt = f"""You are a careful document-grounded assistant. Answer using only the context below.
If the context does not contain the answer, say you cannot find it in the uploaded documents.
Do not invent facts. Cite relevant sources using [filename, page N].

CONTEXT:
{context}

QUESTION:
{question}

ANSWER:"""
    response = _ollama.chat(model=settings.ollama_model, messages=[{"role": "user", "content": prompt}])
    sources = []
    seen = set()
    for meta, distance in zip(metas, distances):
        key = (meta["document_id"], meta["page"])
        if key not in seen:
            seen.add(key)
            sources.append({"filename": meta["filename"], "page": meta["page"], "score": round(1 - float(distance), 4)})
    return {"answer": response["message"]["content"], "sources": sources}
