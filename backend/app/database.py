import sqlite3
from pathlib import Path
from .config import settings

Path(settings.metadata_db).parent.mkdir(parents=True, exist_ok=True)

def connect():
    db = sqlite3.connect(settings.metadata_db)
    db.row_factory = sqlite3.Row
    return db

def init_db():
    with connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS documents (
            id TEXT PRIMARY KEY, workspace_id TEXT NOT NULL, filename TEXT NOT NULL,
            chunks INTEGER NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")

def add_document(doc_id: str, workspace_id: str, filename: str, chunks: int):
    with connect() as db:
        db.execute("INSERT INTO documents(id, workspace_id, filename, chunks) VALUES (?, ?, ?, ?)",
                   (doc_id, workspace_id, filename, chunks))

def list_documents(workspace_id: str):
    with connect() as db:
        rows = db.execute("SELECT id, filename, chunks, created_at FROM documents WHERE workspace_id=? ORDER BY created_at DESC", (workspace_id,)).fetchall()
        return [dict(row) for row in rows]

def delete_document(doc_id: str, workspace_id: str) -> bool:
    with connect() as db:
        cur = db.execute("DELETE FROM documents WHERE id=? AND workspace_id=?", (doc_id, workspace_id))
        return cur.rowcount > 0
